"""Static count of coefficient/column pairs in the hot loop for the generated 64^3 grid.

The original CSR stays intact. The operation count is for the source-level loops
of panel<4>, panel<1> and scalar tails. No hardware traffic is inferred here.
"""
import csv
from pathlib import Path

root = Path(__file__).resolve().parents[1]
side = 64
n = side**3


def count(threads):
    def cut(t):
        return t*(n//threads) + min(t, n % threads)
    def degree(i):
        return 2 if i in (0, side-1) else 3
    covered16 = covered4 = scalar = shared = loads = logical = 0
    for t in range(threads):
        i, stop = cut(t), cut(t+1)
        while i < stop:
            x, y, z = i%side, i//side%side, i//side**2
            width = degree(x)*degree(y)*degree(z)
            # Only x=1..62 can form a translated run. Clip at each thread boundary.
            size = 1 if x in (0, side-1) else min(stop-i, side-1-x)
            blocks16, tail = divmod(size, 16)
            blocks4, rest = divmod(tail, 4)
            covered16 += blocks16*16
            covered4 += blocks4*4
            scalar += rest
            shared += (size-rest)*width
            logical += size*width
            loads += (blocks16+blocks4+rest)*width
            i += size
    return covered16, covered4, scalar, shared, logical, loads


def report():
    path = root/"results"/"release"/"plan.csv"
    with path.open(encoding="ascii", newline="") as f:
        results = {int(r["threads"]): r for r in csv.DictReader(f) if r["matrix"] == "stencil27"}
    for t in (1, 2, 4, 6, 12):
        val = count(t)
        keys = ("panel16_rows", "panel4_rows", "scalar_only_rows", "shared_nnz", "nnz")
        if tuple(int(results[t][k]) for k in keys) != val[:5] or sum(val[:3]) != n:
            raise ValueError("inconsistent plan at "+str(t))
        print(f"{t:2} threads | pairs {val[4]:,} -> {val[5]:,} | reduction {1-val[5]/val[4]:.2%}")


if __name__ == "__main__":
    report()
