"""Synthetic CLI tests; no customer records or external calls."""
import json
from decimal import Decimal
from pathlib import Path
import subprocess
import sys
import tempfile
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

    def test_journal_balanced_double_import_holds(self):
        lines = [dict(journal_id="j1", account="cash", debit="100", credit="0"),
                 dict(journal_id="j1", account="revenue", debit="0", credit="100")]
        rc, result = run("journal", lines=lines + lines)
        self.assertEqual((rc, result["status"]), (2, "HOLD"))
        self.assertEqual(result["duplicate_line_candidates"],
                         [{"journal_id": "j1", "repeated_rows": 2}])
        self.assertEqual(result["journals"],
                         [{"id": "j1", "debit": "200.00", "credit": "200.00", "difference": "0.00"}])
        self.assertEqual(result["evidence"], "ARITHMETIC_ONLY")

    def test_journal_duplicate_decimal_spellings(self):
        rc, result = run("journal", lines=[line("a", "1", "0"),
                                            line("a", "1.00", "-0.00"),
                                            line("a", "0", "2")])
        self.assertEqual((rc, result["status"]), (2, "HOLD"))
        self.assertEqual(result["duplicate_line_candidates"],
                         [{"journal_id": "a", "repeated_rows": 1}])
        self.assertEqual(result["journals"][0]["debit"], "2.00")

    def test_journal_duplicates_preserve_imbalance(self):
        rc, result = run("journal", lines=[line("a", "1", "0"),
                                            line("a", "1", "0"),
                                            line("a", "0", "1")])
        self.assertEqual((rc, result["status"]), (2, "NOT_RECONCILED"))
        self.assertEqual(result["journals"][0]["difference"], "1.00")
        self.assertEqual(result["duplicate_line_candidates"],
                         [{"journal_id": "a", "repeated_rows": 1}])

    def test_journal_equal_amounts_different_identity_not_duplicates(self):
        lines = []
        for jid in ("a", "b"):
            lines.extend([dict(journal_id=jid, account="cash", debit="1", credit="0"),
                          dict(journal_id=jid, account="other", debit="1", credit="0"),
                          dict(journal_id=jid, account="revenue", debit="0", credit="2")])
        rc, result = run("journal", lines=lines)
        self.assertEqual((rc, result["status"]), (0, "ARITHMETIC_TIED"))
        self.assertNotIn("duplicate_line_candidates", result)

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


    def test_currency_minor_unit_precision_and_receipt(self):
        for currency, scale, amount in (("JPY", 0, "1"), ("USD", 2, "1.01"),
                                        ("KWD", 3, "1.001"), ("CLF", 4, "1.0001")):
            with self.subTest(currency=currency):
                data = dict(operation="journal", currency=currency, scale=scale,
                            lines=[line("a", amount, "0"), line("a", "0", amount)])
                rc, result = run_raw(json.dumps(data).encode())
                self.assertEqual((rc, result["status"]), (0, "ARITHMETIC_TIED"))
                self.assertEqual((result["scale"], result["iso_minor_unit"],
                                  result["precision_basis"], result["iso_minor_unit_snapshot"]),
                                 (scale, scale, "iso_minor_unit", "2026-09-17"))
                for wrong in set(range(5)) - {scale}:
                    self.assertEqual(run_raw(json.dumps(dict(data, scale=wrong)).encode())[0], 2)
        for currency in ("ZZZ", "XAU", "XTS", "XXX", "BGN"):
            data = dict(operation="journal", currency=currency, scale=2,
                        lines=[line("a", "1", "0"), line("a", "0", "1")])
            self.assertEqual(run_raw(json.dumps(data).encode())[0], 2)

    def test_explicit_book_precision_is_not_iso_validation(self):
        data = dict(operation="journal", currency="USD", scale=4,
                    precision_basis="caller_declared_book",
                    lines=[line("a", "1.0001", "0"), line("a", "0", "1.0001")])
        rc, result = run_raw(json.dumps(data).encode())
        self.assertEqual((rc, result["status"]), (0, "ARITHMETIC_TIED"))
        self.assertEqual((result["scale"], result["iso_minor_unit"], result["precision_basis"]),
                         (4, 2, "caller_declared_book"))
        rc, result = run_raw(json.dumps(dict(data, currency="BGN")).encode())
        self.assertEqual((rc, result["iso_minor_unit"]), (0, None))
        for bad in (None, True, "auto", [], {}):
            self.assertEqual(run_raw(json.dumps(dict(data, precision_basis=bad)).encode())[0], 2)
        for currency in ("XTS", "XXX"):
            self.assertEqual(run_raw(json.dumps(dict(data, currency=currency)).encode())[0], 2)
        self.assertEqual(run_raw(json.dumps(dict(data, scale=3)).encode())[0], 2)

    def test_account_alias_mapping_preserves_distinct_identity(self):
        lines = [dict(journal_id="j1", account="1000 Cash", debit="1", credit="0"),
                 dict(journal_id="j1", account="4000/Revenue", debit="0", credit="1")]
        for row in lines:
            self.assertEqual(run("journal", lines=[row])[0], 2)
        mapped = [dict(lines[0], account="acct:1000"), dict(lines[1], account="acct:4000")]
        self.assertEqual(run("journal", lines=mapped)[0], 0)
        self.assertEqual(run("journal", lines=mapped + mapped)[1]["status"], "HOLD")

    def test_payment_allocation_partial_and_unapplied(self):
        data = dict(documents=[dict(id="a",party="p",amount="100"),
                               dict(id="b",party="p",amount="80")],
                    payments=[dict(id="x",party="p",amount="130"),
                              dict(id="y",party="p",amount="25")],
                    allocations=[dict(id="1",document="a",payment="x",amount="100"),
                                 dict(id="2",document="b",payment="x",amount="20"),
                                 dict(id="3",document="b",payment="y",amount="25")])
        rc, result = run("payment_allocation", **data)
        self.assertEqual((rc,result["status"]), (0,"COMPUTED"))
        self.assertEqual(result["total_allocated"], "145.00")
        self.assertEqual(result["total_open"], "35.00")
        self.assertEqual(result["total_unapplied"], "10.00")
        self.assertEqual(result["documents"][1]["open"], "35.00")
        self.assertEqual(result["payments"][0]["unapplied"], "10.00")

    def test_payment_allocation_invalid(self):
        doc = dict(id="a",party="p",amount="100")
        payment = dict(id="x",party="p",amount="50")
        link = dict(id="1",document="a",payment="x",amount="30")
        cases = [
            ([doc,doc],[payment],[link]),
            ([doc],[payment,payment],[link]),
            ([doc],[payment],[link,link]),
            ([doc],[payment],[link,dict(link,id="2")]),
            ([dict(doc,amount="20")],[payment],[link]),
            ([doc],[dict(payment,party="q")],[link]),
            ([doc],[payment],[dict(link,document="missing")]),
            ([doc],[payment],[dict(link,amount="0")]),
            ([doc],[payment],[dict(link,amount="-1")]),
        ]
        for docs,pays,links in cases:
            with self.subTest(docs=docs,pays=pays,links=links):
                self.assertEqual(run("payment_allocation",documents=docs,
                                     payments=pays,allocations=links)[0],2)

    def test_balance_rollforward_individual_ties(self):
        a = dict(id="a",opening="100",increases=["20","5"],
                 decreases=["15"],reported_closing="110")
        b = dict(id="b",opening="-10",increases=["30"],
                 decreases=["5"],reported_closing="15")
        rc,result = run("balance_rollforward",accounts=[a,b])
        self.assertEqual((rc,result["status"]),(0,"ARITHMETIC_TIED"))
        self.assertEqual(result["accounts"][1]["computed_closing"],"15.00")
        rc,result = run("balance_rollforward",accounts=[
            dict(a,reported_closing="109"),dict(b,reported_closing="16")])
        self.assertEqual((rc,result["status"]),(2,"NOT_RECONCILED"))
        self.assertEqual([x["difference"] for x in result["accounts"]],["1.00","-1.00"])

    def test_balance_rollforward_invalid(self):
        row = dict(id="a",opening="0",increases=["10"],decreases=[],
                   reported_closing="10")
        for accounts in ([],[row,row],[dict(row,increases=["-1"])],
                         [dict(row,reported_closing=None)]):
            self.assertEqual(run("balance_rollforward",accounts=accounts)[0],2)

    def test_cost_allocation_rounding_and_zero_weights(self):
        args = dict(pool="10.00", rounding_policy="largest_remainder_id_order",
                    weights=[dict(id="c",weight=1),dict(id="b",weight=1),
                             dict(id="a",weight=1),dict(id="zero",weight=0)])
        rc, result = run("cost_allocation", **args)
        self.assertEqual((rc,result["status"]),(0,"COMPUTED"))
        self.assertEqual([x["amount"] for x in result["allocations"]],
                         ["3.34","3.33","3.33","0.00"])
        args["weights"].reverse()
        self.assertEqual(run("cost_allocation",**args),(rc,result))
        for bad in ([],[dict(id="a",weight=0)],[dict(id="a",weight=True)],
                    [dict(id="a",weight=-1)],[dict(id="a",weight=1)]*2):
            self.assertEqual(run("cost_allocation",**dict(args,weights=bad))[0],2)
        self.assertEqual(run("cost_allocation",**dict(args,rounding_policy="unknown"))[0],2)

    def test_book_depreciation_rounding_and_residual(self):
        args = dict(cost="10.00",residual="1.00",periods=7,
                    rounding_policy="cumulative_floor")
        rc,result=run("straight_line_book",**args)
        self.assertEqual((rc,result["status"]),(0,"COMPUTED"))
        self.assertEqual([p["charge"] for p in result["periods"]],
                         ["1.28","1.29","1.28","1.29","1.28","1.29","1.29"])
        self.assertEqual(result["periods"][-1]["accumulated"],"9.00")
        self.assertEqual(result["periods"][-1]["closing_carrying_amount"],"1.00")
        for bad in (dict(residual="11"),dict(periods=0),dict(periods=True),
                    dict(periods=2001),dict(rounding_policy="unknown")):
            self.assertEqual(run("straight_line_book",**dict(args,**bad))[0],2)

    def test_variance_zero_negative_and_rounding(self):
        items=[dict(id="a",actual="40",budget="0"),
               dict(id="b",actual="-80",budget="-100"),
               dict(id="c",actual="320.01",budget="320.00"),
               dict(id="d",actual="319.98",budget="320.00"),
               dict(id="e",actual="400.02",budget="400.00"),
               dict(id="f",actual="400.06",budget="400.00")]
        args=dict(items=items,percent_policy="absolute_budget_half_even_2")
        rc,result=run("budget_variance",**args)
        self.assertEqual((rc,result["status"]),(0,"COMPUTED"))
        self.assertEqual([x["variance"] for x in result["items"]],
                         ["40.00","20.00","0.01","-0.02","0.02","0.06"])
        self.assertEqual([x["percent"] for x in result["items"]],
                         [None,"20.00","0.00","-0.01","0.00","0.02"])
        self.assertEqual(result["items"][0]["percent_status"],"NOT_APPLICABLE")
        for bad in ([],items+[items[0]],[dict(items[0],actual=None)]):
            self.assertEqual(run("budget_variance",**dict(args,items=bad))[0],2)
        self.assertEqual(run("budget_variance",**dict(args,percent_policy="unknown"))[0],2)

    def test_statement_independent_ties(self):
        args=dict(opening=dict(assets="100",liabilities="40",equity="60",cash="30"),
                  closing=dict(assets="130",liabilities="50",equity="80",cash="45"),
                  income=["70"],expenses=["45"],reported_profit="25",
                  other_equity_movements=["-5"],
                  cash_flows=dict(operating=["20"],investing=["-10"],
                                  financing=["5"],other=[]),
                  cash_statement_open="30",cash_statement_close="45")
        rc,result=run("statement_ties",**args)
        self.assertEqual((rc,result["status"]),(0,"ARITHMETIC_TIED"))
        self.assertEqual(len(result["differences"]),7)
        self.assertTrue(all(x=="0.00" for x in result["differences"].values()))
        # Same net errors cannot cancel across independently checked statements.
        bad=dict(args,closing=dict(args["closing"],assets="131",cash="46"),
                 reported_profit="24")
        rc,result=run("statement_ties",**bad)
        self.assertEqual((rc,result["status"]),(2,"NOT_RECONCILED"))
        self.assertEqual(result["differences"]["closing_balance_sheet"],"1.00")
        self.assertEqual(result["differences"]["income_statement"],"1.00")
        self.assertEqual(result["differences"]["closing_cash_cross_statement"],"-1.00")
        self.assertEqual(result["differences"]["cash_rollforward"],"0.00")
        for bad in (dict(args,other_equity_movements=["0"]),
                    dict(args,cash_statement_open="29"),
                    dict(args,opening=dict(args["opening"],assets="99"))):
            self.assertEqual(run("statement_ties",**bad)[0],2)
        self.assertEqual(run("statement_ties",**dict(args,cash_flows={}))[1]["status"],
                         "INVALID_INPUT")

    def test_periodic_fifo_quantity_and_value_tie(self):
        layers=[dict(id="old",date="2026-01-01",quantity=5,unit_cost="2.00"),
                dict(id="new",date="2026-01-02",quantity=7,unit_cost="3.00")]
        args=dict(layers=layers,issued_quantity=8,reported_quantity=4,reported_value="12")
        rc,result=run("periodic_fifo",**args)
        self.assertEqual((rc,result["status"]),(0,"ARITHMETIC_TIED"))
        self.assertEqual(result["cost_issued"],"19.00")
        self.assertEqual(result["closing_layers"],[dict(id="new",quantity=4,
                                                      unit_cost="3.00",value="12.00")])
        rc,result=run("periodic_fifo",**dict(args,reported_quantity=5))
        self.assertEqual((rc,result["quantity_difference"],result["value_difference"]),
                         (2,-1,"0.00"))
        self.assertEqual(run("periodic_fifo",**dict(args,reported_value="13"))[0],2)
        for bad in (dict(issued_quantity=13),dict(issued_quantity=True),
                    dict(layers=list(reversed(layers))),dict(layers=[layers[0]]*2),
                    dict(layers=[dict(layers[0],quantity=0)])):
            self.assertEqual(run("periodic_fifo",**dict(args,**bad))[0],2)
        rc,result=run("periodic_fifo",**dict(args,issued_quantity=12,
                                            reported_quantity=0,reported_value="0"))
        self.assertEqual((rc,result["closing_layers"]),(0,[]))

    def test_intercompany_exact_reciprocal_ties(self):
        ar = dict(claim="X", entity="A", counterparty="B", side="receivable", amount="10.10")
        ap = dict(claim="X", entity="B", counterparty="A", side="payable", amount="10.10")
        rc, result = run("intercompany_ties", balances=[ap, ar])
        self.assertEqual((rc, result["status"], result["evidence"]),
                         (0, "ARITHMETIC_TIED", "ARITHMETIC_ONLY"))
        self.assertEqual(result["claims"], [dict(creditor="A", debtor="B", claim="X",
            receivable="10.10", payable="10.10", difference="0.00", status="ARITHMETIC_TIED")])
        self.assertEqual(run("intercompany_ties", balances=[ar, ap])[1], result)

    def test_intercompany_offset_and_missing_side(self):
        ar = dict(claim="X", entity="A", counterparty="B", side="receivable", amount="10")
        ap = dict(claim="X", entity="B", counterparty="A", side="payable", amount="9")
        rc, result = run("intercompany_ties", balances=[ar, ap,
            dict(ar, claim="Y", amount="9"), dict(ap, claim="Y", amount="10")])
        self.assertEqual((rc, result["status"]), (2, "NOT_RECONCILED"))
        self.assertEqual([r["difference"] for r in result["claims"]], ["1.00", "-1.00"])
        for rows_ in ([dict(ar, amount="0")], [ar, dict(ap, counterparty="C")],
                      [ar, dict(ap, claim="Y")], [ar, dict(ap, entity="A", counterparty="B")]):
            rc, result = run("intercompany_ties", balances=rows_)
            self.assertEqual((rc, result["status"]), (2, "NOT_RECONCILED"))
            self.assertTrue(all(r["status"] == "MISSING_SIDE" and r["difference"] is None
                                for r in result["claims"]))
        rc, result = run("intercompany_ties", balances=[dict(ar, amount="0"),
                                                       dict(ap, amount="0")])
        self.assertEqual((rc, result["claims"][0]["difference"]), (0, "0.00"))

    def test_intercompany_invalid_rows(self):
        ar = dict(claim="X", entity="A", counterparty="B", side="receivable", amount="10")
        for rows_ in ([], [ar, ar], [dict(ar, counterparty="A")],
                      [dict(ar, side="other")], [dict(ar, amount="-1")],
                      [dict(ar, amount="0.001")], [dict(ar, currency="EUR")]):
            rc, result = run("intercompany_ties", balances=rows_)
            self.assertEqual((rc, result["status"]), (2, "INVALID_INPUT"))

    def test_discounted_cash_flows_exact_and_signed(self):
        args = dict(initial="-100", flows=["110"], rate_bps=1000,
                    rounding_policy="total_half_even")
        rc, result = run("discounted_cash_flows", **args)
        self.assertEqual((rc, result["npv"], result["undiscounted_total"]),
                         (0, "0.00", "10.00"))
        for changes, expected in ((dict(initial="-100", flows=["60", "60"]), "4.13"),
                                  (dict(initial="-100", flows=["-10", "100"], rate_bps=0), "-10.00"),
                                  (dict(initial="-100", flows=["90"], rate_bps=-1000), "0.00")):
            self.assertEqual(run("discounted_cash_flows", **dict(args, **changes))[1]["npv"], expected)

    def test_discounted_cash_flows_round_once_half_even(self):
        args = dict(initial="0", rate_bps=10000, rounding_policy="total_half_even")
        for flows, expected in ((["0.01"], "0.00"), (["0.03"], "0.02"),
                                (["-0.03"], "-0.02"), (["0.01", "0.02"], "0.01")):
            self.assertEqual(run("discounted_cash_flows", **dict(args, flows=flows))[1]["npv"], expected)

    def test_discounted_cash_flows_invalid_and_bounds(self):
        args = dict(initial="-100", flows=["110"], rate_bps=1000,
                    rounding_policy="total_half_even")
        for changes in (dict(initial="1"), dict(rate_bps=True), dict(rate_bps=-10000),
                        dict(rate_bps=100001), dict(flows=[]), dict(flows=["1"]*121),
                        dict(flows=[1]), dict(flows=["0.001"]), dict(rounding_policy="each"),
                        dict(rate_bps=-9000, flows=["1000000000000"]*120)):
            self.assertEqual(run("discounted_cash_flows", **dict(args, **changes))[1]["status"],
                             "INVALID_INPUT")

    def test_population_ties_preserve_identity_and_missing_zero(self):
        a = [dict(id="a", amount="10"), dict(id="b", amount="-10"), dict(id="z", amount="0")]
        rc, result = run("population_ties", source=a, target=list(reversed(a)))
        self.assertEqual((rc, result["status"], result["source_total"]), (0, "ARITHMETIC_TIED", "0.00"))
        rc, result = run("population_ties", source=a, target=[dict(id="a", amount="9"),
                                      dict(id="b", amount="-9"), dict(id="other", amount="0")])
        self.assertEqual((rc, result["source_total"], result["target_total"]), (2, "0.00", "0.00"))
        self.assertEqual([r["status"] for r in result["items"]],
                         ["NOT_RECONCILED", "NOT_RECONCILED", "MISSING_SOURCE", "MISSING_TARGET"])
        self.assertEqual([r["difference"] for r in result["items"]], ["1.00", "-1.00", None, None])

    def test_population_ties_invalid_and_one_sided(self):
        a = [dict(id="a", amount="0")]
        for source, target in (([], []), (a+a, a), (a, a+a),
                               ([dict(id="a", amount=True)], a)):
            self.assertEqual(run("population_ties", source=source, target=target)[1]["status"],
                             "INVALID_INPUT")
        rc, result = run("population_ties", source=[], target=a)
        self.assertEqual((rc, result["items"][0]["status"]), (2, "MISSING_SOURCE"))

    def _integrated_close_inputs(self):
        # Fictional accrual-basis book; independent expected balances below.
        # Opening: cash 1000, AR 100, inventory 100, equipment net 200,
        # AP 100, equity 1300. No tax or financing activity in this fixture.
        events = [
            ("sale", "ar", "revenue", "300"),
            ("collection", "cash", "ar", "250"),
            ("purchase", "inventory", "ap", "120"),
            ("payment", "ap", "cash", "150"),
            ("cost", "cogs", "inventory", "80"),
            ("payroll", "wages", "cash", "70"),
            ("depreciation", "depreciation", "equipment", "20"),
        ]
        journals = []
        for jid, debit, credit, n in events:
            journals.extend([dict(journal_id=jid, account=debit, debit=n, credit="0"),
                             dict(journal_id=jid, account=credit, debit="0", credit=n)])
        accounts = [
            dict(id="cash", opening="1000", increases=["250"], decreases=["150", "70"], reported_closing="1030"),
            dict(id="ar", opening="100", increases=["300"], decreases=["250"], reported_closing="150"),
            dict(id="inventory", opening="100", increases=["120"], decreases=["80"], reported_closing="140"),
            dict(id="equipment", opening="200", increases=[], decreases=["20"], reported_closing="180"),
            dict(id="ap", opening="100", increases=["120"], decreases=["150"], reported_closing="70"),
            dict(id="equity", opening="1300", increases=["130"], decreases=[], reported_closing="1430"),
        ]
        population = [dict(id=k, amount=v) for k,v in
                      (("cash","1030"),("ar","150"),("inventory","140"),("equipment","180"),
                       ("ap","-70"),("equity","-1430"))]
        statements = dict(
            opening=dict(assets="1400", liabilities="100", equity="1300", cash="1000"),
            closing=dict(assets="1500", liabilities="70", equity="1430", cash="1030"),
            income=["300"], expenses=["80","70","20"], reported_profit="130",
            other_equity_movements=[], cash_flows=dict(operating=["250","-150","-70"],
                investing=[], financing=[], other=[]),
            cash_statement_open="1000", cash_statement_close="1030")
        return journals, accounts, population, statements

    def test_integrated_close_nominal(self):
        journals, accounts, population, statements = self._integrated_close_inputs()
        rc, result = run("journal", lines=journals)
        self.assertEqual((rc, result["status"], len(result["journals"])), (0, "ARITHMETIC_TIED", 7))
        rc, result = run("balance_rollforward", accounts=accounts)
        self.assertEqual((rc, result["status"]), (0, "ARITHMETIC_TIED"))
        self.assertEqual([r["computed_closing"] for r in result["accounts"]],
                         ["1030.00","150.00","140.00","180.00","70.00","1430.00"])
        # Derive the target from computed balances, not a copy of the oracle.
        target = [dict(id=r["id"], amount=str(Decimal(r["computed_closing"]) *
                       (-1 if r["id"] in ("ap", "equity") else 1)))
                  for r in result["accounts"]]
        # Independently derive normal-signed movements from journal lines.
        movement = {}
        for line in journals:
            key = line["account"]
            movement[key] = movement.get(key, Decimal(0)) + Decimal(line["debit"]) - Decimal(line["credit"])
        for row in accounts:
            key = row["id"]
            normal = -1 if key in ("ap", "equity") else 1
            net = (sum(map(Decimal, row["increases"])) -
                   sum(map(Decimal, row["decreases"])))
            if key == "equity":
                self.assertEqual(net, -sum(movement[k] for k in
                                 ("revenue", "cogs", "wages", "depreciation")))
            else:
                self.assertEqual(net, movement[key] * normal)
        rc, result = run("population_ties", source=population,
                         target=list(reversed(target)))
        self.assertEqual((rc, result["status"], result["source_total"]),
                         (0, "ARITHMETIC_TIED", "0.00"))
        rc, result = run("statement_ties", **statements)
        self.assertEqual((rc, result["computed_profit"], result["cash_change"]),
                         (0, "130.00", "30.00"))
        self.assertTrue(all(n == "0.00" for n in result["differences"].values()))
        rc, result = run("cash_forecast", opening="1030", periods=[
            dict(id="next", inflow="150", outflow="70")])
        self.assertEqual((rc, result["periods"][0]["closing"]), (0, "1110.00"))

    def test_integrated_close_compound_false_green(self):
        journals, accounts, population, statements = self._integrated_close_inputs()
        # Reclassify 10 from AR to cash in reported balances. The trial balance
        # and statements still tie, but independent account/population checks fail.
        accounts[0]["reported_closing"] = "1040"
        accounts[1]["reported_closing"] = "140"
        target = [dict(r) for r in population]
        target[0]["amount"], target[1]["amount"] = "1040", "140"
        statements["closing"]["cash"] = "1040"
        statements["cash_statement_close"] = "1040"
        statements["cash_flows"]["operating"] = ["260","-150","-70"]
        self.assertEqual(run("journal", lines=journals)[0], 0)
        self.assertEqual(run("statement_ties", **statements)[0], 0)
        rc, result = run("balance_rollforward", accounts=accounts)
        self.assertEqual((rc, result["status"]), (2, "NOT_RECONCILED"))
        self.assertEqual([r["difference"] for r in result["accounts"][:2]], ["-10.00","10.00"])
        rc, result = run("population_ties", source=population, target=target)
        self.assertEqual((rc, result["source_total"], result["target_total"]), (2,"0.00","0.00"))
        differences = {r["id"]:r["difference"] for r in result["items"]}
        self.assertEqual((differences["cash"], differences["ar"]), ("-10.00","10.00"))

    def test_integrated_close_missing_event_and_stale_report(self):
        journals, accounts, population, statements = self._integrated_close_inputs()
        # Omitting an entire balanced event cannot be detected by journal balance.
        omitted = [r for r in journals if r["journal_id"] != "payroll"]
        self.assertEqual(run("journal", lines=omitted)[0], 0)
        # Independent event inventory detects an omitted payroll and a
        # replacement event of the same amount even when aggregate totals tie.
        source = [dict(id=k, amount=v) for k,v in
                  (("sale","300"),("collection","250"),("purchase","120"),
                   ("payment","150"),("cost","80"),("payroll","70"),("depreciation","20"))]
        target = [dict(id=r["journal_id"], amount=r["debit"]) for r in omitted
                  if Decimal(r["debit"]) > 0]
        target.append(dict(id="other", amount="70"))
        rc, result = run("population_ties", source=source, target=target)
        self.assertEqual((rc, result["source_total"], result["target_total"]), (2,"990.00","990.00"))
        states = {r["id"]:r["status"] for r in result["items"]}
        self.assertEqual((states["other"], states["payroll"]), ("MISSING_SOURCE","MISSING_TARGET"))
        # Corrected AR source adds 10 revenue; stale report is unchanged.
        accounts[1]["increases"] = ["300","10"]
        self.assertEqual(run("balance_rollforward", accounts=accounts)[0], 2)
        statements["income"] = ["300","10"]
        rc, result = run("statement_ties", **statements)
        self.assertEqual(rc, 2)
        self.assertEqual(result["differences"]["income_statement"], "10.00")

    def test_integrated_payroll_liability_and_funding(self):
        # Fictional opening cash/equity 500, no other assets/liabilities.
        # Gross wages 100, worker withholding 20, employer contribution 10,
        # cash paid to workers 80; later remit 15 and borrow 50.
        journals = [
            dict(journal_id="payroll", account="wages", debit="100", credit="0"),
            dict(journal_id="payroll", account="employer_cost", debit="10", credit="0"),
            dict(journal_id="payroll", account="cash", debit="0", credit="80"),
            dict(journal_id="payroll", account="withholding", debit="0", credit="20"),
            dict(journal_id="payroll", account="employer_due", debit="0", credit="10"),
            dict(journal_id="remit", account="withholding", debit="15", credit="0"),
            dict(journal_id="remit", account="cash", debit="0", credit="15"),
            dict(journal_id="loan", account="cash", debit="50", credit="0"),
            dict(journal_id="loan", account="debt", debit="0", credit="50"),
        ]
        self.assertEqual(run("journal", lines=journals)[0], 0)
        movements = {}
        for row in journals:
            k = row["account"]
            movements[k] = movements.get(k, Decimal(0)) + Decimal(row["debit"]) - Decimal(row["credit"])
        opening = {"cash": Decimal(500), "equity": Decimal(-500)}
        closing = {k: opening.get(k, Decimal(0)) + movements.get(k, Decimal(0))
                   for k in ("cash", "withholding", "employer_due", "debt")}
        closing["equity"] = opening["equity"] + movements["wages"] + movements["employer_cost"]
        oracle = [dict(id=k, amount=v) for k,v in
                  (("cash","455"),("withholding","-5"),("employer_due","-10"),
                   ("debt","-50"),("equity","-390"))]
        target = [dict(id=k, amount=str(v)) for k,v in closing.items()]
        rc, result = run("population_ties", source=oracle, target=target)
        self.assertEqual((rc, result["status"], result["source_total"]), (0, "ARITHMETIC_TIED", "0.00"))
        args = dict(opening=dict(assets="500",liabilities="0",equity="500",cash="500"),
                    closing=dict(assets="455",liabilities="65",equity="390",cash="455"),
                    income=[], expenses=["100","10"], reported_profit="-110",
                    other_equity_movements=[],
                    cash_flows=dict(operating=["-80","-15"], investing=[], financing=["50"], other=[]),
                    cash_statement_open="500",cash_statement_close="455")
        self.assertEqual(run("statement_ties", **args)[0], 0)
        liabilities = [
            dict(id="withholding",opening="0",increases=["20"],decreases=["15"],reported_closing="5"),
            dict(id="employer_due",opening="0",increases=["10"],decreases=[],reported_closing="10")]
        self.assertEqual(run("balance_rollforward", accounts=liabilities)[0], 0)
        # Reclassifying five across distinct obligation identities keeps the
        # total liability and statement equations green but must fail.
        liabilities[0]["reported_closing"] = "0"
        liabilities[1]["reported_closing"] = "15"
        rc, result = run("balance_rollforward", accounts=liabilities)
        self.assertEqual((rc, [r["difference"] for r in result["accounts"]]), (2, ["5.00","-5.00"]))
        self.assertEqual(run("statement_ties", **args)[0], 0)
        # Next-period independently evidenced remittance 15 and debt 50.
        rc, result = run("cash_forecast", opening="455", periods=[
            dict(id="next",inflow="0",outflow="65")])
        self.assertEqual((rc,result["periods"][0]["closing"]), (0,"390.00"))

    def test_targeted_mutations_are_rejected_by_regressions(self):
        # Trusted local source only. Mutate temporary copies, never the
        # installed helper. Each selected test must pass on the original
        # and fail by assertion (not crash/import failure) on its mutant.
        source = SCRIPT.read_text(encoding="utf-8")
        tests = Path(__file__).read_text(encoding="utf-8")
        mutants = [
            ("journal_duplicate_detection", "            if key in seen:\n                duplicates[jid]",
             "            if False:\n                duplicates[jid]",
             "test_journal_balanced_double_import_holds"),
            ("journal_aggregate", "all(a == b for a,b in groups.values())",
             "sum(a-b for a,b in groups.values()) == 0",
             "test_net_zero_cannot_mask_separate_unbalanced_journals"),
            ("rollforward_aggregate", '        out.update(status="ARITHMETIC_TIED" if tied else "NOT_RECONCILED",\n                   accounts=results)',
             '        out.update(status="ARITHMETIC_TIED" if sum(D(r["difference"]) for r in results) == 0 else "NOT_RECONCILED",\n                   accounts=results)',
             "test_balance_rollforward_individual_ties"),
            ("statement_cross_tie_removed", 'cf_close-closing["cash"]',
             'D(0)', "test_statement_independent_ties"),
            ("missing_intercompany_zero", 'difference = None if receivable is None or payable is None else receivable-payable',
             'difference = (receivable or D(0))-(payable or D(0))',
             "test_intercompany_offset_and_missing_side"),
            ("npv_period_zero", 'discounted += units * factor ** period',
             'discounted += units * factor ** (period - 1)',
             "test_discounted_cash_flows_exact_and_signed"),
            ("npv_ties_away", '2 * r == discounted.denominator and q % 2',
             '2 * r == discounted.denominator',
             "test_discounted_cash_flows_round_once_half_even"),
            ("population_aggregate", '        out.update(status="ARITHMETIC_TIED" if tied else "NOT_RECONCILED",\n                   source_count=len(source)',
             '        out.update(status="ARITHMETIC_TIED" if sum(source.values(), D(0)) == sum(target.values(), D(0)) else "NOT_RECONCILED",\n                   source_count=len(source)',
             "test_population_ties_preserve_identity_and_missing_zero"),
        ]
        with tempfile.TemporaryDirectory(prefix="accounting-mutations-") as directory:
            root = Path(directory)
            helper = root / "accounting_checks.py"
            test_file = root / "test_accounting_checks.py"
            test_file.write_text(tests, encoding="utf-8")
            for name, anchor, replacement, method in mutants:
                with self.subTest(mutant=name):
                    self.assertEqual(source.count(anchor), 1, name)
                    mutant = source.replace(anchor, replacement, 1)
                    self.assertNotEqual(mutant, source)
                    compile(mutant, str(helper), "exec")
                    helper.write_text(source, encoding="utf-8")
                    command = [sys.executable, "-B", str(test_file), "AccountingChecks." + method]
                    baseline = subprocess.run(command, capture_output=True, text=True, timeout=15, check=False)
                    self.assertEqual(baseline.returncode, 0, name)
                    helper.write_text(mutant, encoding="utf-8")
                    changed = subprocess.run(command, capture_output=True, text=True, timeout=15, check=False)
                    self.assertEqual(changed.returncode, 1, name)
                    self.assertIn("FAIL: " + method, changed.stderr, name)
                    self.assertNotIn("ERROR:", changed.stderr, name)
                    self.assertIn("AssertionError", changed.stderr, name)

    def _graph_node(self, key, recorded="r1", current="r1", deps=(),
                    complete=True, usable=True):
        return dict(id=key, recorded_revision=recorded, current_revision=current,
                    coverage_complete=complete, usable=usable,
                    dependencies=[dict(id=k, revision=r) for k,r in deps])

    def _graph_run(self, nodes):
        return run_raw(json.dumps(dict(operation="dependency_status", nodes=nodes)).encode())

    def test_dependency_graph_transitive_and_independent(self):
        node = self._graph_node
        graph = [node("invoice"), node("ar", deps=[("invoice","r1")]),
                 node("close", deps=[("ar","r1")]),
                 node("forecast", deps=[("close","r1"),("ar","r1")]),
                 node("tax", deps=[("close","r1")]), node("unrelated")]
        rc, result = self._graph_run(graph)
        self.assertEqual((rc, result["status"], result["evidence"]),
                         (0, "GRAPH_CONSISTENT", "DEPENDENCY_GRAPH_ONLY"))
        graph[0]["current_revision"] = "r2"
        rc, result = self._graph_run(graph)
        self.assertEqual((rc, result["status"]), (2, "HOLD"))
        by_id = {r["id"]:r for r in result["nodes"]}
        self.assertEqual(by_id["invoice"]["reasons"], ["OWN_REVISION_CHANGED"])
        self.assertEqual(by_id["ar"]["changed_dependencies"], ["invoice"])
        self.assertEqual(by_id["forecast"]["held_dependencies"], ["ar","close"])
        self.assertEqual(by_id["tax"]["held_dependencies"], ["close"])
        self.assertEqual(by_id["unrelated"]["status"], "GRAPH_CONSISTENT")
        self.assertEqual(self._graph_run(list(reversed(graph)))[1], result)

    def test_dependency_graph_unknown_missing_revoked_and_recovery(self):
        node = self._graph_node
        graph = [node("source",current=None), node("unknown",deps=[("source","r1")]),
                 node("missing",deps=[("absent","r1")]),
                 node("incomplete",complete=False), node("revoked",usable=False),
                 node("approval",deps=[("revoked","r1")]), node("unrelated")]
        rc, result = self._graph_run(graph)
        self.assertEqual(rc, 2)
        states = {r["id"]:r for r in result["nodes"]}
        self.assertEqual(states["unknown"]["unknown_dependencies"], ["source"])
        self.assertEqual(states["missing"]["missing_dependencies"], ["absent"])
        self.assertEqual(states["incomplete"]["reasons"], ["DEPENDENCY_COVERAGE_UNKNOWN"])
        self.assertEqual(states["revoked"]["reasons"], ["EVIDENCE_NOT_USABLE"])
        self.assertEqual(states["approval"]["held_dependencies"], ["revoked"])
        self.assertEqual(states["unrelated"]["status"], "GRAPH_CONSISTENT")
        # A changed node newly evidenced at r2 still cannot revive an old
        # dependent that refers to r1, or a held dependent at matching r2.
        graph = [node("source",recorded="r2",current="r2"),
                 node("report",deps=[("source","r1")])]
        self.assertEqual(self._graph_run(graph)[0], 2)
        graph[1]["dependencies"][0]["revision"] = "r2"
        graph[1]["usable"] = False
        self.assertEqual(self._graph_run(graph)[0], 2)
        # Caller supplies newly verified evidence; no approval is granted.
        graph[1]["usable"] = True
        self.assertEqual(self._graph_run(graph)[1]["status"], "GRAPH_CONSISTENT")

    def test_dependency_graph_invalid_cycles_duplicates_and_scope_fields(self):
        node = self._graph_node
        for graph in ([], [node("a"),node("a")],
                      [node("a",deps=[("a","r1")])],
                      [node("a",deps=[("b","r1"),("b","r1")]),node("b")],
                      [node("a",deps=[("b","r1")]),node("b",deps=[("a","r1")])],
                      [node("a",complete=1)], [node("a",current="")],
                      [dict(node("a"),tenant="untrusted")]):
            with self.subTest(graph=graph):
                rc,result = self._graph_run(graph)
                self.assertEqual((rc,result["status"]),(2,"INVALID_INPUT"))
                self.assertNotIn("nodes",result)
        rc,result = run_raw(b'{"operation":"dependency_status","nodes":[],"nodes":[]}')
        self.assertEqual((rc,result["status"]),(2,"INVALID_INPUT"))

    def test_dependency_graph_deep_chain_and_multi_parent(self):
        node = self._graph_node
        # Iterative evaluation must not hit Python's recursion limit.
        graph = [node("n0",current="r2")]
        graph.extend(node("n"+str(i),deps=[("n"+str(i-1),"r1")])
                     for i in range(1,1101))
        graph.append(node("independent"))
        # Compact JSON keeps the fixture under the existing 256 KiB input cap.
        rc,result = run_raw(json.dumps(dict(operation="dependency_status",nodes=graph),
                                       separators=(",",":")).encode())
        self.assertEqual(rc,2)
        self.assertEqual(sum(r["status"]=="HOLD" for r in result["nodes"]),1101)
        self.assertEqual(next(r for r in result["nodes"] if r["id"]=="independent")["status"],
                         "GRAPH_CONSISTENT")

    def _preference_fixture(self):
        binding = dict(principal="user-a", tenant="tenant-a", namespace="overlay-a",
                       scope="user-local")
        request = dict(binding=binding, expected_generation="g1", target_version="0.9.1",
                       target_tree="a"*40, action="set",
                       preferences={"report-detail":"concise"}, expires_at=200)
        observed = dict(binding=dict(binding), generation="g1", installed_version="0.9.1",
                        installed_tree="a"*40, state="ABSENT",
                        overlay_version=None, overlay_tree=None)
        return dict(operation="preference_preflight", observed=observed,
                    request=request, approved=json.loads(json.dumps(request)), now=100)

    def _preference_run(self, data):
        return run_raw(json.dumps(data).encode())

    def test_preference_consent_exact_payload_scope_and_expiry(self):
        data = self._preference_fixture()
        rc,result = self._preference_run(data)
        self.assertEqual((rc,result["status"],result["evidence"]),
                         (0,"PREFLIGHT_CONSISTENT","CONSENT_COMPARISON_ONLY"))
        self.assertNotIn("concise",json.dumps(result))
        self.assertNotIn("tenant-a",json.dumps(result))
        for field,value,reason in (
                ("preferences",{"report-detail":"detailed"},"CONSENT_PAYLOAD_MISMATCH"),
                ("binding",dict(data["request"]["binding"],tenant="tenant-b"),"SCOPE_MISMATCH"),
                ("binding",dict(data["request"]["binding"],scope="organization-local"),"SCOPE_MISMATCH"),
                ("target_tree","b"*40,"TARGET_PACKAGE_CHANGED")):
            case=self._preference_fixture()
            case["request"][field]=value
            rc,result=self._preference_run(case)
            self.assertEqual(rc,2)
            self.assertIn(reason,result["reasons"])
        case=self._preference_fixture()
        case["now"]=200
        self.assertIn("CONSENT_EXPIRED",self._preference_run(case)[1]["reasons"])
        case["approved"]=None
        self.assertIn("CONSENT_NOT_ESTABLISHED",self._preference_run(case)[1]["reasons"])

    def test_preference_stale_absence_and_concurrent_update(self):
        case=self._preference_fixture()
        # Save then revoke, leaving an absent state with a new generation.
        case["observed"]["generation"]="g3"
        rc,result=self._preference_run(case)
        self.assertEqual((rc,result["reasons"]),(2,["STALE_GENERATION"]))
        case["observed"].update(state="PRESENT",overlay_version="0.9.1",
                                overlay_tree="a"*40,generation="g4")
        self.assertIn("STALE_GENERATION",self._preference_run(case)[1]["reasons"])
        case["request"]["expected_generation"]="g4"
        self.assertIn("CONSENT_PAYLOAD_MISMATCH",self._preference_run(case)[1]["reasons"])
        case["approved"]=json.loads(json.dumps(case["request"]))
        self.assertEqual(self._preference_run(case)[0],0)
        case["observed"]["generation"]="ABSENT"
        self.assertEqual(self._preference_run(case)[1]["status"],"INVALID_INPUT")

    def test_preference_migration_and_revocation(self):
        case=self._preference_fixture()
        case["observed"].update(state="PRESENT",overlay_version="0.9.0",overlay_tree="b"*40)
        self.assertIn("RECONCILIATION_REQUIRED",self._preference_run(case)[1]["reasons"])
        case["request"]["action"]="migrate"
        self.assertIn("CONSENT_PAYLOAD_MISMATCH",self._preference_run(case)[1]["reasons"])
        case["approved"]=json.loads(json.dumps(case["request"]))
        self.assertEqual(self._preference_run(case)[0],0)
        case["observed"].update(state="ABSENT",overlay_version=None,overlay_tree=None,generation="g2")
        self.assertIn("MIGRATION_SOURCE_NOT_ESTABLISHED",self._preference_run(case)[1]["reasons"])
        case["observed"]["state"]="INVALID"
        case["request"].update(action="revoke",preferences=None,expected_generation="g2")
        case["approved"]=json.loads(json.dumps(case["request"]))
        self.assertEqual(self._preference_run(case)[0],0)
        case["observed"]=None
        self.assertIn("PRIVATE_STATE_NOT_ESTABLISHED",self._preference_run(case)[1]["reasons"])

    def test_preference_invalid_values_and_types(self):
        for fields in (dict(preferences={"approval-limit":"100"}),
                       dict(preferences={"report-detail":True}),
                       dict(preferences={"report-detail":"unsafe"}),
                       dict(target_tree="0"*40),dict(expires_at=True),
                       dict(expected_generation="ABSENT"),dict(action="revoke"),
                       dict(action="unsupported")):
            case=self._preference_fixture()
            case["request"].update(fields)
            self.assertEqual(self._preference_run(case)[1]["status"],"INVALID_INPUT")
        rc,result=run_raw(b'{"operation":"preference_preflight","operation":"journal"}')
        self.assertEqual((rc,result["status"]),(2,"INVALID_INPUT"))

    def test_preference_schema_manifest_and_helper_allowlist_agree(self):
        # Actual packaged schema and manifest, not an invented host.
        root=Path(__file__).resolve().parents[1]
        schema=json.loads((root/"preferences/schema.json").read_text(encoding="utf-8"))
        manifest=json.loads((root/"pack.json").read_text(encoding="utf-8"))
        example=json.loads((root/"preferences/example.json").read_text(encoding="utf-8"))
        properties=schema["properties"]["preferences"]["properties"]
        self.assertEqual(set(properties),{s["key"] for s in manifest["preference_slots"]})
        self.assertEqual(example["base_skill_version"],schema["properties"]["base_skill_version"]["const"])
        self.assertEqual(example["base_package_tree_sha1"],"0"*40)
        for slot in manifest["preference_slots"]:
            key=slot["key"]
            self.assertEqual(set(slot["choices"]),set(properties[key]["enum"]))
            self.assertIn(slot["default"],slot["choices"])
            for value in slot["choices"]:
                case=self._preference_fixture()
                case["request"]["preferences"]={key:value}
                case["approved"]=json.loads(json.dumps(case["request"]))
                self.assertEqual(self._preference_run(case)[0],0)
        # Check the code-level allowlist contains no undeclared choices.
        import runpy
        code=runpy.run_path(str(SCRIPT))["PREFERENCE_VALUES"]
        self.assertEqual({k:set(v) for k,v in code.items()},
                         {k:set(v["enum"]) for k,v in properties.items()})

if __name__ == "__main__":
    unittest.main()
