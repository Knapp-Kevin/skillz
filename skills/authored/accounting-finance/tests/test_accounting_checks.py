"""Synthetic CLI tests; no customer records or external calls."""
import json
from pathlib import Path
import subprocess
import sys
import unittest

SCRIPT = Path(__file__).resolve().parent / "accounting_checks.py"
if not SCRIPT.is_file():
    SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "accounting_checks.py"


def run_raw(raw):
    p = subprocess.run([sys.executable, "-B", str(SCRIPT)], input=raw,
                       capture_output=True, timeout=5, check=False)
    if p.stderr:
        raise AssertionError("Unexpected stderr")
    return p.returncode, json.loads(p.stdout)


def run(operation, **fields):
    return run_raw(json.dumps(dict(operation=operation, currency="USD", scale=2,
                                   **fields)).encode())


def line(journal, debit, credit):
    return dict(journal_id=journal, account="synthetic", debit=debit, credit=credit)


class AccountingChecks(unittest.TestCase):
    def test_journal_exact_decimal(self):
        rc, result = run("journal", lines=[line("a", "0.10", "0"),
                                            line("a", "0.20", "0"),
                                            line("a", "0", "0.30")])
        self.assertEqual((rc, result["status"]), (0, "ARITHMETIC_TIED"))
        self.assertEqual(result["journals"][0]["difference"], "0.00")
        self.assertEqual(result["evidence"], "ARITHMETIC_ONLY")

    def test_net_zero_cannot_mask_separate_unbalanced_journals(self):
        rc, result = run("journal", lines=[line("a", "10", "0"), line("b", "0", "10")])
        self.assertEqual((rc, result["status"]), (2, "NOT_RECONCILED"))
        self.assertEqual([x["difference"] for x in result["journals"]], ["10.00", "-10.00"])

    def test_journal_invalid_sides_and_empty(self):
        for lines in ([], [line("a", "1", "1")], [line("a", "0", "0")],
                      [line("a", "-1", "0")]):
            with self.subTest(lines=lines):
                self.assertEqual(run("journal", lines=lines),
                                 (2, {"status":"INVALID_INPUT", "evidence":"NOT_COMPUTED"}))

    def test_reconciliation_requires_all_three_ties(self):
        fixture = dict(statement_open="100", statement_close="120", statement_activity=["20"],
                       book_open="100", book_close="110", book_activity=["10"],
                       statement_adjustments=["-10"], book_adjustments=[])
        rc, result = run("reconciliation", **fixture)
        self.assertEqual((rc, result["status"]), (0, "ARITHMETIC_TIED"))
        self.assertEqual(result["adjusted_statement"], "110.00")
        fixture["statement_activity"] = ["19"]
        rc, result = run("reconciliation", **fixture)
        self.assertEqual((rc, result["status"]), (2, "NOT_RECONCILED"))
        self.assertEqual(result["adjusted_difference"], "0.00")
        self.assertEqual(result["statement_rollforward_difference"], "-1.00")
        fixture["statement_activity"] = ["20"]
        fixture["statement_adjustments"] = ["-9"]
        self.assertEqual(run("reconciliation", **fixture)[0], 2)

    def test_aging_boundaries_and_unknown(self):
        from datetime import date, timedelta
        cutoff = date(2026, 6, 30)
        days = [-1, 0, 1, 30, 31, 60, 61, 90, 91, None]
        items = [dict(id=str(i), due_date=None if d is None else
                      (cutoff - timedelta(days=d)).isoformat(), open_amount="1.00")
                 for i,d in enumerate(days)]
        rc, result = run("aging", as_of=cutoff.isoformat(), items=items)
        self.assertEqual(rc, 0)
        self.assertEqual(result["total"], "10.00")
        self.assertEqual(result["buckets"], {"CURRENT":"2.00", "1_30":"2.00",
                         "31_60":"2.00", "61_90":"2.00", "OVER_90":"1.00",
                         "UNKNOWN_DUE":"1.00"})
        for bad in ([], items + [items[0]], [dict(items[0], due_date="2026-02-30")],
                    [dict(items[0], open_amount="-1")]):
            with self.subTest(bad=bad):
                self.assertEqual(run("aging", as_of=cutoff.isoformat(), items=bad)[0], 2)

    def test_forecast_rollforward_and_shortfall(self):
        periods = [dict(id="p1", inflow="20", outflow="150"),
                   dict(id="p2", inflow="50", outflow="0")]
        rc, result = run("cash_forecast", opening="100", periods=periods)
        self.assertEqual(rc, 0)
        self.assertEqual([p["closing"] for p in result["periods"]], ["-30.00", "20.00"])
        self.assertEqual([p["shortfall"] for p in result["periods"]], ["30.00", "0.00"])
        self.assertEqual(result["periods"][1]["opening"], "-30.00")
        for bad in ([], periods + [periods[0]], [dict(periods[0], inflow="-1")]):
            self.assertEqual(run("cash_forecast", opening="100", periods=bad)[0], 2)

    def test_bad_decimal_and_fields(self):
        for value in (1.1, None, True, "NaN", "1e2", "1.001", "1000000000001", "1,000"):
            with self.subTest(value=value):
                self.assertEqual(run("journal", lines=[line("a", value, "0")])[0], 2)
        self.assertEqual(run("journal", lines=[dict(line("a", "1", "0"), currency="EUR")])[0], 2)
        self.assertEqual(run("tax", tax_year=2026)[0], 2)

    def test_input_limits_and_duplicate_keys(self):
        for raw in (b'{"operation":"journal","operation":"aging"}',
                    b'{"scale":NaN}', b'\xff', b'[' * 3000, b' ' * 262145):
            with self.subTest(size=len(raw)):
                self.assertEqual(run_raw(raw), (2, {"status":"INVALID_INPUT", "evidence":"NOT_COMPUTED"}))
        self.assertEqual(run("journal", lines=[line("a", "1", "0")] * 2001)[0], 2)

    def test_currency_scale_are_explicit(self):
        for currency, scale in (("usd", 2), ("USD", True), ("USD", 5), ("US", 2)):
            raw = json.dumps(dict(operation="journal", currency=currency, scale=scale,
                                  lines=[line("a", "1", "0")])).encode()
            self.assertEqual(run_raw(raw)[0], 2)


if __name__ == "__main__":
    unittest.main()
