"""Reproduce the paired PyData/Sparse measurements from two local checkouts."""

import argparse
import csv
import gc
import hashlib
import importlib
import importlib.util
import statistics
import sys
import time
from pathlib import Path

import numpy as np
import scipy.io
import sparse

BASE_SHA = "e85be1eec50d8e3dd0653c71a3b9a09ebfcc23da"
MATRICES = {
    "email-EuAll": "45b93a767f37105dee48d6ba0689a27b34458139239d1a309d4f5cc1e0834344",
    "mac_econ_fwd500": "af42fcc1e72ef6c470ed247358cd7dd19dcf4d3e05acd354087717b66abc1684",
}


def factories(base):
    current = importlib.import_module("sparse.numba_backend._common")
    source = Path(base) / "sparse/numba_backend/_common.py"
    for path, digest in (
        (source, "e8a0dc97a766036590e434e00fc39295581b879920a281d3e32ac47eb61b4088"),
        (Path(current.__file__), "a89a573f4af2fb1d8a8035a7de075aa95ae6681ff0335d41636194d8885acc11"),
    ):
        if hashlib.sha256(path.read_text(encoding="utf-8").encode()).hexdigest() != digest:
            raise ValueError(f"kernel module checksum mismatch for {path}")
    spec = importlib.util.spec_from_file_location("sparse.numba_backend._common_before", source)
    old = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = old
    spec.loader.exec_module(old)
    return current, old._dot_csr_ndarray_type, current._dot_csr_ndarray_type


def cases(inputs):
    for density in (0.001, 0.01):
        for columns in (None, 1, 8):
            rng = np.random.default_rng(seed=42)
            a = sparse.random(
                (1000, 1000), density=density, random_state=rng, format="gcxs", compressed_axes=(0,)
            )
            b = rng.random(1000 if columns is None else (1000, columns))
            yield f"rng-{density}", a, b, a.to_scipy_sparse() @ b
    if inputs:
        for name, digest in MATRICES.items():
            path = inputs / (name + ".mtx")
            if hashlib.sha256(path.read_bytes()).hexdigest() != digest:
                raise ValueError(f"input checksum mismatch for {name}")
            csr = scipy.io.mmread(path).tocsr()
            b = ((37 * np.arange(csr.shape[1], dtype=np.int64) + 17) % 1031 - 515) / 517.0
            yield name, sparse.GCXS.from_scipy_sparse(csr), b, csr @ b


def measure(a, b, repeat):
    start = time.perf_counter_ns()
    for _ in range(repeat):
        a @ b
    return time.perf_counter_ns() - start


def run(args):
    common, before, after = factories(args.base)
    print("Active kernel:", common.__file__)
    try:
        with args.output.open("x", encoding="utf-8", newline="") as out:
            writer = csv.writer(out, lineterminator="\n")
            writer.writerow(
                [
                    "run",
                    "case",
                    "rows",
                    "cols",
                    "nnz",
                    "rhs",
                    "pair",
                    "first",
                    "loops",
                    "base_total_ns",
                    "pr_total_ns",
                    "max_abs_error_vs_scipy",
                ]
            )
            for name, a, b, oracle in cases(args.inputs):
                rhs = "vector" if b.ndim == 1 else str(b.shape[1])
                assert tuple(a.compressed_axes) == (0,)
                answers = []
                for factory in [before, after]:
                    common._dot_csr_ndarray_type = factory
                    for _ in range(5):
                        result = a @ b
                    assert factory(a.dtype, b.dtype).signatures
                    answers.append(result)
                original, revised = answers
                assert original.dtype == revised.dtype == oracle.dtype
                assert original.shape == revised.shape == oracle.shape
                assert original.tobytes() == revised.tobytes()
                np.testing.assert_allclose(revised, oracle, rtol=1e-12, atol=1e-12)
                error = np.max(np.abs(revised - oracle))
                loops = max(1, min(1000, round(8_000_000 / (measure(a, b, 10) / 10))))
                samples = [[], []]
                gc.disable()
                try:
                    for pair in range(args.pairs):
                        order = [0, 1] if (pair + args.run) % 2 else [1, 0]
                        for i in order:
                            common._dot_csr_ndarray_type = [before, after][i]
                            samples[i].append(measure(a, b, loops))
                        writer.writerow(
                            [
                                args.run,
                                name,
                                *a.shape,
                                a.nnz,
                                rhs,
                                pair + 1,
                                ["base", "pr"][order[0]],
                                loops,
                                samples[0][-1],
                                samples[1][-1],
                                error,
                            ]
                        )
                finally:
                    gc.enable()
                out.flush()
                t0, t1 = (statistics.median(series) / loops / 1000 for series in samples)
                print(
                    f"{name:16} {rhs:6} {a.nnz:8d} nnz  {t0:9.2f} -> {t1:9.2f} us  {t0 / t1:.3f}x  err {error:.3g}"
                )
    finally:
        common._dot_csr_ndarray_type = after


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--base", type=Path, required=True, help=f"Clean, trusted checkout at {BASE_SHA}"
    )
    parser.add_argument(
        "--inputs", type=Path, help="Directory containing the two optional Matrix Market files"
    )
    parser.add_argument("--pairs", type=int, default=16)
    parser.add_argument("--run", type=int, default=1)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if not __debug__:
        parser.error("run without -O to keep result checks enabled")
    if args.pairs < 2 or args.pairs % 2 or args.run <= 0:
        parser.error("use a positive run number and a positive even pair count")
    run(args)
