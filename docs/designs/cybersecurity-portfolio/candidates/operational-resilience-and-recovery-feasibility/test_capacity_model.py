import unittest
from fractions import Fraction
from capacity_model import model, object_pairs


def interval(h="1", a="0", c="0", m="0"):
    return dict(hours=h, arrival_rate=a, capacity_rate=c, minimum_rate=m)


def run(*rows, initial="0"):
    return model(dict(work_unit="items", initial_backlog=initial, intervals=list(rows)))


class CapacityCases(unittest.TestCase):
    def test_backlog_carry(self):
        r = run(interval("3", "12", "8", "10"), interval("1", "4", "10", "5"))
        a, b = r["intervals"]
        self.assertEqual(a["final_backlog"], "12")
        self.assertEqual(b["final_backlog"], "6")
        self.assertFalse(a["capacity_meets_minimum"])

    def test_zero_demand_distinction(self):
        x = run(interval(c="10", m="5"))["intervals"][0]
        self.assertTrue(x["capacity_meets_minimum"])
        self.assertFalse(x["modeled_delivery_meets_minimum"])
        self.assertEqual(x["modeled_completed"], "0")

    def test_exact_fraction_and_conservation(self):
        r = run(interval("0.3", "1", "0.1", "0.2"), initial="0.2")
        x = r["intervals"][0]
        self.assertEqual(Fraction(x["final_backlog"]), Fraction("0.47"))
        self.assertEqual(Fraction(x["initial_backlog"]) + Fraction(x["arrivals"]),
                         Fraction(x["modeled_completed"]) + Fraction(x["final_backlog"]))
        self.assertFalse(r["observed_behavior"])
        self.assertFalse(r["safety_or_recovery_verdict"])

    def test_no_negative_or_invalid_values(self):
        for bad in ("-1", "NaN", "1e3", "", True, 1, None):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                run(interval(a=bad))
        with self.assertRaises(ValueError):
            run(interval(h="0"))

    def test_unknown_fields_and_bounds(self):
        with self.assertRaises(ValueError):
            run(dict(interval(), unsafe="true"))
        with self.assertRaises(ValueError):
            run()
        with self.assertRaises(ValueError):
            run(*[interval()] * 129)
        with self.assertRaises(ValueError):
            object_pairs([("x", 1), ("x", 2)])


if __name__ == "__main__":
    unittest.main()
