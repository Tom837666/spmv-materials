"""Audit the paired timing files and print per-case statistics."""

import csv
import sys
from collections import Counter, defaultdict
from pathlib import Path
from statistics import median, quantiles


def summarize(directory):
    cases = defaultdict(list)
    expected = {}
    for name, nnz in [("rng-0.001", 1000), ("rng-0.01", 10000)]:
        for rhs in ("vector", "1", "8"):
            expected[name, rhs] = (1000, 1000, nnz)
    expected["email-EuAll", "vector"] = (265214, 265214, 420045)
    expected["mac_econ_fwd500", "vector"] = (206500, 206500, 1273389)
    for run in (1, 2, 3):
        with (directory / f"run-{run}.csv").open(encoding="utf-8", newline="") as src:
            for row in csv.DictReader(src):
                key = row["case"], row["rhs"]
                pair = int(row["pair"])
                if tuple(int(row[k]) for k in ("rows", "cols", "nnz")) != expected[key]:
                    raise ValueError(f"{key} shape or nnz")
                if int(row["run"]) != run or row["first"] != ("base" if (pair + run) % 2 == 0 else "pr"):
                    raise ValueError(f"{key} order")
                if float(row["max_abs_error_vs_scipy"]) != 0:
                    raise ValueError(f"{key} reference mismatch")
                n = int(row["loops"])
                x = int(row["base_total_ns"])
                y = int(row["pr_total_ns"])
                if min(x, y, n) <= 0:
                    raise ValueError(f"{key} timing")
                cases[key].append((run, pair, x / n / 1000, y / n / 1000, x / y))
    if set(cases) != set(expected):
        raise ValueError("wrong cases")
    print("case,rhs,base_us,pr_us,ratio_medians,paired_q1,paired_median,paired_q3,wins,pairs")
    for key, samples in cases.items():
        if Counter((r, p) for r, p, *_ in samples) != Counter(
            (r, p) for r in range(1, 4) for p in range(1, 17)
        ):
            raise ValueError(f"{key} missing or duplicate pairs")
        _, _, before, after, ratios = zip(*samples)
        b, a = median(before), median(after)
        q1, q2, q3 = quantiles(ratios, n=4, method="inclusive")
        wins = sum(s > 1 for s in ratios)
        print(
            f"{key[0]},{key[1]},{b:.3f},{a:.3f},{b / a:.4f},{q1:.4f},{q2:.4f},{q3:.4f},{wins},{len(ratios)}"
        )


if __name__ == "__main__":
    summarize(Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent / "initial")
