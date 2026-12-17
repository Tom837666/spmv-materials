"""Compare the two standalone saved SpMV vectors with a fresh SciPy Matrix Market read."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import numpy as np
import scipy
from scipy.io import mmread

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT/"results"/"extensions"


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("core", type=Path, help="local checkout of Tom837666/hpcg, branch course/spmv")
    args = cli.parse_args()
    print(f"NumPy {np.__version__}, SciPy {scipy.__version__}")
    total = 0
    for name in ["mac_econ_fwd500", "email-EuAll"]:
        d = DATA/name
        expected = json.loads((d/"oracle.json").read_text(encoding="utf-8"))
        info = json.loads((d/"environment.json").read_text(encoding="utf-8"))
        matrix = args.core/"course-spmv"/"inputs"/(name+".mtx")
        if sha(matrix) != info["matrix_sha256"] or info["vector_mode"] != "generated":
            raise ValueError("Wrong input " + name)
        if sha(d/"product.csv") != expected["checked_sha"]:
            raise ValueError("Wrong saved product " + name)
        a = mmread(str(matrix)).tocsr()
        if a.shape != (expected["rows"], expected["rows"]) or a.nnz != expected["nnz"]:
            raise ValueError("Wrong matrix size " + name)
        j = np.arange(a.shape[1], dtype=np.int64)
        x = ((37*j + 17) % 1031 - 515) / 517.0
        y = a @ x
        with (d/"product.csv").open(encoding="ascii", newline="") as f:
            rows = csv.DictReader(f)
            def ordered():
                for i, row in enumerate(rows, 1):
                    if int(row["row"]) != i:
                        raise ValueError("Out-of-order product row")
                    yield float(row["y"])
            got = np.fromiter(ordered(), dtype=np.float64)
        if got.shape != y.shape or not np.isfinite(got).all() or not np.isfinite(y).all():
            raise ValueError("Incomplete or non-finite product")
        np.testing.assert_allclose(got, y, rtol=expected["rtol"], atol=expected["atol"])
        err = np.max(np.abs(got-y))
        print(f"PASS {name}  rows={len(y)}  nnz={a.nnz}  max_abs_error={err:.12g}")
        total += len(y)
    print(f"PASS {total} saved outputs")


if __name__ == "__main__":
    main()
