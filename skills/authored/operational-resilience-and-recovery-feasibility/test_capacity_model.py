import unittest
import json
import random
import subprocess
import sys
from pathlib import Path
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

    def test_interval_model_properties(self):
        rng = random.Random(20261203)
        for _ in range(100):
            initial = str(rng.randrange(101))
            rows = [interval(str(rng.randrange(1, 5)), str(rng.randrange(21)),
                             str(rng.randrange(21)), str(rng.randrange(21)))
                    for _ in range(rng.randrange(1, 8))]
            result = run(*rows, initial=initial)
            self.assertEqual(result["comparator_semantics"], "interval_average_only")
            previous = Fraction(initial)
            for supplied, output in zip(rows, result["intervals"]):
                h, d, c, m = (Fraction(supplied[k]) for k in
                              ("hours", "arrival_rate", "capacity_rate", "minimum_rate"))
                completed = Fraction(output["modeled_completed"])
                final = Fraction(output["final_backlog"])
                self.assertEqual(Fraction(output["initial_backlog"]), previous)
                self.assertEqual(previous + d*h, completed + final)
                self.assertEqual(completed, min(previous + d*h, c*h))
                self.assertGreaterEqual(final, 0)
                self.assertEqual(output["capacity_meets_minimum"], c >= m)
                self.assertEqual(output["modeled_delivery_meets_minimum"], completed/h >= m)
                previous = final

    def test_cli_fails_closed_without_echo(self):
        cli = Path(__file__).with_name("capacity_model.py")
        for data in (b'{"secret":"marker-DO-NOT-ECHO","secret":1}',
                     b' ' * 65537, b'[' * 1200 + b']' * 1200, b'\xff'):
            with self.subTest(size=len(data)):
                result = subprocess.run([sys.executable, "-B", str(cli)],
                                        input=data, capture_output=True, timeout=5)
                self.assertEqual(result.returncode, 2)
                self.assertEqual(result.stdout, b"")
                self.assertNotIn(b"marker-DO-NOT-ECHO", result.stderr)
                self.assertIn(b"CAPACITY_MODEL_HOLD", result.stderr)

    def test_cli_valid_exact_input(self):
        cli = Path(__file__).with_name("capacity_model.py")
        data = dict(work_unit="items", initial_backlog="0",
                    intervals=[interval("3", "12", "8", "10")])
        result = subprocess.run([sys.executable, "-B", str(cli)],
                                input=json.dumps(data).encode("utf-8"),
                                capture_output=True, timeout=5)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout), model(data))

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


    def test_delivery_limit_distinguishes_demand_capacity_and_both(self):
        for row, expected in (
            (interval(a="0", c="10", m="5"), "DEMAND_LIMITED"),
            (interval(a="10", c="3", m="5"), "CAPACITY_LIMITED"),
            (interval(a="1", c="3", m="5"), "DEMAND_AND_CAPACITY_LIMITED"),
            (interval(a="10", c="8", m="5"), "MINIMUM_MET"),
        ):
            with self.subTest(expected=expected):
                self.assertEqual(run(row)["intervals"][0]["delivery_limit"], expected)

    def test_unknown_is_not_zero_and_unit_is_not_echoed(self):
        with self.assertRaises(ValueError):
            run(interval(c=None))
        data = dict(work_unit="private-project-label", initial_backlog="0", intervals=[interval()])
        result = model(data)
        self.assertEqual(result["intervals"][0]["potential_capacity_rate"], "0")
        self.assertEqual(result["work_unit"], "generic_work_unit")
        self.assertNotIn("private-project-label", json.dumps(result))
        with self.assertRaises(ValueError):
            model(dict(data, cohorts=[]))


if __name__ == "__main__":
    unittest.main()
