"""Run after --build. Set BECS_WORKLOADS to include the Blood executable."""

import csv
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from build import HERE, PROGRAMS, TARGET
from model import SCENES, checked_times, model


CLIENTS = PROGRAMS.copy()
if "BECS_WORKLOADS" in os.environ:
    CLIENTS["becs"] = Path(os.environ["BECS_WORKLOADS"]).resolve(strict=True)
RUN = [sys.executable, HERE / "run.py"]


class ModelTests(unittest.TestCase):
    def test_exact_small_outputs(self):
        self.assertEqual(model("sparse", 4, 2).body,
                         b"2 8\n2 15\n0 0\n0 0\n7 2\n8 3\n")
        self.assertEqual(model("relations", 3, 2).body,
                         b"2 61\n1 18\n0 0\n9 9\n0 0\n")
        self.assertEqual(model("fragmented", 5, 2).body,
                         b"1 3\n1 5\n1 0\n5 1\n3 2\n4 3\n5 4\n")

    def test_tail_and_full_periods(self):
        for scene in SCENES:
            expected = model(scene, 1025, 145)
            rows = [tuple(map(int, row.split())) for row in expected.body.splitlines()]
            trace, state = rows[:145], rows[145:]
            self.assertEqual(len(state), 1025)
            if scene == "sparse":
                chosen = [a for a, b in state if a and b]
            elif scene == "relations":
                self.assertTrue(all(a == b for a, b in state))
                chosen = [(i + 1) * a for i, (a, _) in enumerate(state) if a]
            else:
                chosen = [a for a, mask in state if mask & 3 == 1]
            self.assertEqual(trace[-1], (len(chosen), sum(chosen)))

    def test_reject_bad_header_trace_and_final_state(self):
        expected = model("relations", 3, 2)
        row = b"relations 3 2 10 20 30\n" + expected.body
        self.assertEqual(checked_times(row.replace(b"\n", b"\r\n"), expected), (10, 20, 30))
        for bad in (b"", row[:-1], row + b"\n", row + b"0 0\n", row.replace(b" 10", b" -1"),
                    row.replace(b" 30", b" 3.0"), row.replace(b"relations", b"sparse"),
                    row.replace(b"3 2 ", b"3 1 "), row.replace(b"1 18", b"1 19"),
                    row.replace(b"9 9", b"9 0"), row.replace(b"0 0\n9 9", b"9 9\n0 0")):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                checked_times(bad, expected)

    def test_require_explicit_parameters(self):
        for args in ("", "sparse 2 1", "sparse 2 --repeat 1", "invalid 2 1 --repeat 1",
                     "sparse +2 1 --repeat 1", "relations 0 1 --repeat 1", "sparse 1 1001 --repeat 1",
                     "fragmented 1 1 --repeat 0", "relations 1 1 --repeat 101",
                     "sparse 1 1 --repeat 1 --only becs", "sparse 1 1 --repeat 1 --baseline before"):
            with self.subTest(args=args):
                run = subprocess.run([*RUN, *args.split()], capture_output=True)
                self.assertEqual(run.returncode, 2)
                self.assertFalse(run.stdout)

    def test_fragmented_has_no_edit_interval(self):
        expected = model("fragmented", 1, 1)
        with self.assertRaises(ValueError):
            checked_times(b"fragmented 1 1 10 5 10\n" + expected.body, expected)


class ProgramTests(unittest.TestCase):
    def test_clients(self):
        for scene in SCENES:
            for n, ticks in [(1, 1), (7, 3), (145, 17), (1025, 145), (73, 1000)]:
                expected = model(scene, n, ticks)
                for name, path in CLIENTS.items():
                    with self.subTest(client=name, scene=scene, n=n, ticks=ticks):
                        raw = subprocess.check_output([path, scene, str(n), str(ticks)])
                        checked_times(raw, expected)

    def test_invalid_arguments(self):
        for args in ([], ["sparse"], ["relations", "2"], ["sparse", "1", "1", "1"],
                     ["unknown", "1", "1"], ["sparse", "0", "1"], ["fragmented", "1", "0"],
                     ["relations", "-1", "1"], ["sparse", "2", "+2"], ["relations", "1", "3x"],
                     ["sparse", "1000001", "1"], ["sparse", "1", "1001"]):
            for name, path in CLIENTS.items():
                with self.subTest(client=name, args=args):
                    result = subprocess.run([path, *args], capture_output=True)
                    self.assertNotEqual(result.returncode, 0)
                    self.assertFalse(result.stdout)

    def test_rotation_and_pairs(self):
        with tempfile.TemporaryDirectory(dir=TARGET) as tmp:
            output = Path(tmp) / "checked.csv"
            args = [*RUN, "relations", "513", "9", "--repeat", "2", "--csv", output]
            if "becs" in CLIENTS:
                args.extend(["--becs", CLIENTS["becs"]])
            subprocess.run(args, check=True, capture_output=True)
            with output.open(encoding="utf-8", newline="") as stream:
                rows = list(csv.DictReader(stream))
            names = list(CLIENTS)
            self.assertEqual([r["program"] for r in rows], names + names[1:] + names[:1])
            summary = tuple(map(str, model("relations", 513, 9).summary()))
            for row in rows:
                self.assertEqual(tuple(row.values())[2:8], summary)
            self.assertNotEqual(subprocess.run(args, capture_output=True).returncode, 0)

        paired = subprocess.check_output(
            [*RUN, "sparse", "7", "3", "--repeat", "2", "--baseline", CLIENTS["flecs"],
             "--becs", CLIENTS.get("becs", CLIENTS["entt"])], text=True, stderr=subprocess.PIPE)
        self.assertEqual([r["program"] for r in csv.DictReader(paired.splitlines())],
                         ["baseline", "becs", "becs", "baseline"])


if __name__ == "__main__":
    unittest.main()
