"""Run with python benchmarks/reference/test_reference.py after --build."""

from io import BytesIO
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import run


if "BECS_MOVEMENT" in os.environ:
    run.PROGRAMS["becs"] = Path(os.environ["BECS_MOVEMENT"]).resolve(strict=True)


class RunnerTests(unittest.TestCase):
    def test_verify_download_and_cached_bytes(self):
        digest = "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"
        with TemporaryDirectory(dir=run.TARGET) as tmp, patch.object(run, "TARGET", Path(tmp)):
            with patch.object(run, "urlopen", return_value=BytesIO(b"bad")):
                with self.assertRaises(ValueError):
                    run.fetch("test/file", digest)
            dest = Path(tmp) / "file"
            self.assertFalse(dest.exists())
            with patch.object(run, "urlopen", return_value=BytesIO(b"abc")) as request:
                run.fetch("test/file", digest)
                run.fetch("test/file", digest)
                request.assert_called_once()
            dest.write_bytes(b"bad")
            with self.assertRaises(ValueError):
                run.fetch("test/file", digest)

    def test_stationary_and_negative_coordinates(self):
        self.assertEqual(run.model(1, 1), (1, 1, 0, 0, 0, 0))
        self.assertEqual(run.model(5, 2), (5, 2, 3, 4, -8, 116))

    def test_protocol(self):
        expected = run.model(5, 2)
        row = b"5 2 3 4 -8 116 0 0"
        self.assertEqual(run.checked_row(row + b"\r\n", expected), row.decode())
        for raw in (row + b"\n\n", row + b" 1", b"prefix " + row,
                    row[:-2], row[:-1] + b"-1", row.replace(b"116", b"115")):
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                run.checked_row(raw, expected)


class ProgramTests(unittest.TestCase):
    def test_baseline_alternates_and_checks_both_clients(self):
        baseline = run.PROGRAMS["flecs"]
        current = run.PROGRAMS.get("becs", run.PROGRAMS["entt"])
        result = subprocess.run(
            [sys.executable, run.__file__, "5", "2", "--csv", "--repeat", "2",
             "--baseline", baseline, "--becs", current],
            check=True, capture_output=True, text=True,
        )
        rows = [line.split(",") for line in result.stdout.splitlines()[1:]]
        self.assertEqual([row[1] for row in rows], ["baseline", "becs", "becs", "baseline"])
        for row in rows:
            self.assertEqual(tuple(map(int, row[2:8])), run.model(5, 2))

    def test_movement(self):
        for n, t in [(1, 1), (2, 2), (4, 1), (5, 2), (1025, 7),
                     (79, 10_000), (1_000_000, 1), (100_000, 120)]:
            expected = run.model(n, t)
            for name, path in run.PROGRAMS.items():
                with self.subTest(name=name, n=n, t=t):
                    raw = subprocess.check_output([path, str(n), str(t)])
                    run.checked_row(raw, expected)

    def test_invalid_arguments(self):
        for args in ([], ["1"], ["1", "1", "1"], ["0", "1"], ["1", "0"],
                     ["-1", "2"], ["1", "2x"], ["1000001", "1"], ["1", "10001"]):
            for name, path in run.PROGRAMS.items():
                with self.subTest(name=name, args=args):
                    result = subprocess.run([path, *args], capture_output=True)
                    self.assertNotEqual(result.returncode, 0)
                    self.assertEqual(result.stdout, b"")


if __name__ == "__main__":
    unittest.main()
