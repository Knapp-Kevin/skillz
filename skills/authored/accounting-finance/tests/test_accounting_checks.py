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

if __name__ == "__main__":
    unittest.main()
