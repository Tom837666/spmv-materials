"""Check the public API against the pinned pre-PR kernel across 81 products."""

import argparse
from pathlib import Path

import numpy as np
import sparse
from compare import factories


def samples():
    same = (
        np.bool_,
        np.int8,
        np.uint8,
        np.int16,
        np.int32,
        np.int64,
        np.uint64,
        np.float32,
        np.float64,
        np.complex64,
        np.complex128,
    )
    mixed = [
        (np.int8, np.uint8),
        (np.float32, np.float64),
        (np.complex64, np.float32),
        (np.float32, np.complex128),
        (np.uint64, np.int64),
        (np.uint64, np.float64),
        (np.bool_, np.float32),
        (np.int64, np.float32),
    ]
    for dt, dx in [(t, t) for t in same] + mixed:
        a = np.array([[0, 0, 0, 0], [0, 2, 0, 3], [0, 0, 0, 0], [4, 0, 101, 0], [0, 0, 0, 0]], dtype=dt)
        x = np.array([19, 0, 23, 0, 31, 0, 37, 0], dtype=dx)[6::-2]
        if np.issubdtype(dt, np.complexfloating):
            a *= 1 + 2j
        if np.issubdtype(dx, np.complexfloating):
            x *= 2 - 1j
        if dt == np.uint64:
            a[3, 0] = 2**63 + 12003
        if dx == np.uint64:
            x[0] = 2**32 + 50015
        x.setflags(write=False)
        yield a, x
    for dt in (np.float32, np.float64, np.complex64, np.complex128):
        large = 2 ** (np.finfo(dt).nmant + 2)
        a = np.array([[large, 1, -large], [0, 0, 0]], dtype=dt)
        if np.issubdtype(dt, np.complexfloating):
            a *= 1 + 1j
        yield a, np.ones(3, dtype=dt)
    for shape in ((0, 0), (0, 3), (3, 0), (3, 4)):
        yield np.zeros(shape), np.ones(shape[1])


def check(base):
    common, before, after = factories(base)
    count = 0
    dense_differences = 0
    try:
        for a, x in samples():
            sa = sparse.GCXS.from_numpy(a, compressed_axes=(0,))
            for left, right, dense in (
                (sa, x, a @ x),
                (sa, x[:, None], a @ x[:, None]),
                (x, sa.T, x @ a.T),
            ):
                common._dot_csr_ndarray_type = before
                old = left @ right
                common._dot_csr_ndarray_type = after
                new = left @ right
                if old.shape != new.shape or old.dtype != new.dtype or old.tobytes() != new.tobytes():
                    raise ValueError(
                        f"PR regression at {a.dtype}, {x.dtype}, {left.shape}, {right.shape}"
                    )
                if not np.allclose(old, dense, equal_nan=True):
                    print(
                        "Both kernels differ from NumPy dense:",
                        a.dtype,
                        x.dtype,
                        left.shape,
                        right.shape,
                    )
                    dense_differences += 1
                count += 1
    finally:
        common._dot_csr_ndarray_type = after
    if count != 81:
        raise ValueError(f"expected 81 comparisons, got {count}")
    print(f"PASS {count} bytewise before/after comparisons")
    print(f"Additional NumPy dense differences in both versions: {dense_differences}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base", type=Path, required=True)
    check(parser.parse_args().base)
