"""Small offline regression tests for the comparison audit."""

from contextlib import redirect_stdout
import csv
from io import StringIO
from pathlib import Path
import tempfile
import unittest

import density
import report
import series


class SeriesTests(unittest.TestCase):
    def test_paired_rows_use_alternating_order_and_per_run_totals(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            header = report.WORKLOAD_COLUMNS
            result = report.workload("sparse", 16, 2).summary()
            samples = [
                [1, "baseline", *result, 100, 8, 3],
                [1, "becs", *result, 101, 3, 5],
                [2, "becs", *result, 102, 2, 4],
                [2, "baseline", *result, 103, 1, 7],
            ]

            def check(rows):
                with (folder / "sparse.csv").open("w", newline="") as stream:
                    csv.writer(stream).writerows([header, *rows])
                return report.read_clients(folder, "sparse", 16, 2, series.PAIR)

            count, timings = check(samples)
            self.assertEqual(count, 2)
            self.assertEqual(timings["becs"], [(101, 3, 5, 8), (102, 2, 4, 6)])
            for bad in (samples[:-1], samples[:2] + samples[2:][::-1]):
                with self.assertRaises(ValueError):
                    check(bad)
            samples[0][-2] = -1
            with self.assertRaises(ValueError):
                check(samples)
            samples[0][-2] = 8
            samples[1][header.index("trace_sha256")] = "0" * 64
            with self.assertRaises(ValueError):
                check(samples)

    def test_density_rejects_missing_cases_wrong_counts_and_negative_durations(self):
        rows = []
        for scene, scale in density.CASES:
            visits, total = density.expected(scene, scale)
            for program in series.PAIR:
                rows.append([scene, str(scale), "1", program, str(visits), str(total),
                             "1", "2", "3", "0", "0", "0", "0"])
        with redirect_stdout(StringIO()):
            density.report(rows)
            for bad in (rows[:-1], rows[2:] + rows[:2]):
                with self.assertRaises(ValueError):
                    density.report(bad)
            for index in (4, 5, 6, 12):
                previous = rows[0][index]
                rows[0][index] = "1" if index < 6 else "-1"
                with self.assertRaises(ValueError):
                    density.report(rows)
                rows[0][index] = previous

    def test_density_matches_a_small_scalar_trace(self):
        original = density.N, density.TICKS
        density.N, density.TICKS = 256, 19
        density.expected.cache_clear()
        try:
            for period in (4, 16, 64):
                visits = total = 0
                scores = {i: i + 1 for i in range(256) if i % period < 2}
                for t in range(19):
                    for i in range(t % period, 256, period):
                        del scores[i]
                    for i in range((t + 2) % period, 256, period):
                        scores[i] = i + 1
                    for i in scores:
                        if i % 3 == 0:
                            scores[i] += t + 1
                            visits += 1
                            total += scores[i]
                self.assertEqual(density.expected("sparse", period), (visits, total))

            for fan in (8, 32, 128):
                total = 0
                for t in range(19):
                    for i in range(256):
                        lane = i % 8
                        steps = len(range(lane, t + 1, 8))
                        target = (i // 8 + lane + steps) % (256 // fan)
                        total += (i + 1) * (target + 1)
                self.assertEqual(density.expected("links", fan), (256 * 19, total))
        finally:
            density.N, density.TICKS = original
            density.expected.cache_clear()


if __name__ == "__main__":
    unittest.main()
