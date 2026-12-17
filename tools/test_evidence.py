"""Regression checks for the supplemental tables, using disposable copies of the data."""
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory
import unittest

import boundary_inputs
import coverage
import reuse_tables


class EvidenceTests(unittest.TestCase):
    def copy(self, source, files):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        dst = Path(tmp.name)
        for name in files:
            shutil.copyfile(source / name, dst / name)
        return dst

    def test_coverage_keeps_the_grid_separate(self):
        values = list(coverage.detail())
        six = next(x for x in coverage.aggregate(values) if x["threads"] == 6)
        self.assertEqual((six["inputs"], six["faster"], six["all_nine"]), (12, 8, 5))
        self.assertAlmostEqual(six["geomean"], 1.259835, places=5)
        self.assertAlmostEqual(six["geomean_no_grid"], 1.102407, places=5)
        self.assertEqual(sum(v["confirmed"] for v in coverage.path_table(values)), 20)

    def test_reuse_needs_all_three_batches(self):
        with self.assertRaisesRegex(ValueError, "three full batches"):
            list(reuse_tables.combine([]))

    def test_reuse_rejects_duplicate_raw_position(self):
        tmp = self.copy(reuse_tables.DATA, ("raw.csv", "summary.csv"))
        raw = tmp / "raw.csv"
        data = raw.read_text(encoding="ascii").splitlines()
        data[2] = data[1]
        raw.write_text("\n".join(data), encoding="ascii")
        with self.assertRaisesRegex(ValueError, "trial|duplicate"):
            reuse_tables.verify_blocks(tmp)

    def test_reuse_rejects_changed_pair_summary(self):
        tmp = self.copy(reuse_tables.DATA, ("raw.csv", "summary.csv"))
        file = tmp / "summary.csv"
        data = file.read_text(encoding="ascii").splitlines()
        row = data[1].split(",")
        row[data[0].split(",").index("current_over_candidate")] = "7.123"
        data[1] = ",".join(row)
        file.write_text("\n".join(data), encoding="ascii")
        with self.assertRaisesRegex(ValueError, "ratio"):
            reuse_tables.verify_blocks(tmp)

    def test_sweep_exact_imbalance_and_constant_nnz(self):
        for p in boundary_inputs.EXCESS:
            rows = boundary_inputs.lengths("imbalance", p)
            loads = [sum(rows[a:a + 10000]) for a in range(0, 60000, 10000)]
            self.assertEqual(sum(loads), 720000)
            self.assertEqual(max(loads) * 100, 120000 * (100 + p))

    def test_sweep_bad_digest_or_shape(self):
        tmp = self.copy(boundary_inputs.DATA, ("inputs.csv", "raw.csv"))
        inputs = tmp / "inputs.csv"
        data = inputs.read_text(encoding="ascii").splitlines()
        data[-1] = data[1]
        inputs.write_text("\n".join(data), encoding="ascii")
        with self.assertRaisesRegex(ValueError, "input count"):
            boundary_inputs.measurements(tmp, False)

    def test_sweep_missing_final_timing(self):
        tmp = self.copy(boundary_inputs.DATA, ("inputs.csv", "raw.csv"))
        raw = tmp / "raw.csv"
        data = raw.read_text(encoding="ascii").splitlines()
        raw.write_text("\n".join(data[:-1]), encoding="ascii")
        with self.assertRaisesRegex(ValueError, "incomplete data"):
            boundary_inputs.measurements(tmp, False)


if __name__ == "__main__":
    unittest.main()
