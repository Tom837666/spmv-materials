"""Generate reproducible Matrix Market inputs for two independent threshold checks.

Run the unmodified custom-matrix benchmark from the pinned core checkout. The
archived samples can be verified without compiling or generating inputs again.
"""
import argparse
from collections import defaultdict
import csv
from datetime import datetime
import hashlib
import io
import json
import math
import os
from pathlib import Path
import platform
from statistics import median
import subprocess
import sys
from tempfile import TemporaryDirectory

import aggregate_runs as pool
from coverage import csv_table
from reuse_tables import STUDY
from verify_submission import require

DATA = pool.data / "coverage" / "sweep"
N = 60000
DEGREES = tuple(range(12, 25))
EXCESS = (0, 5, 10, 14, 15, 16, 20, 25, 30, 50)
STEPS = (4093, 5087, 8191)
METHODS = ("rows", "nnz", "avx2", "nnz_avx2", "adaptive", "split")
SOURCES = ("src/matrix.hpp", "src/kernels.hpp", "src/split_rows.hpp",
           "experiments/matrix_bench.cpp", "experiments/benchmark_matrix.py")
RAW = "rows,cols,nnz,threads,method,trial,batch,ms,max_abs_error".split(",")


def specs():
    levels = [("degree", v) for v in DEGREES] + [("imbalance", v) for v in EXCESS]
    for ix, step in enumerate(STEPS):
        for j in range(len(levels)):
            axis, value = levels[(7 * j + 5 * ix) % len(levels)]
            yield axis, value, step


def lengths(axis, value):
    if axis == "degree":
        return [value] * N
    # At mean degree 12 the ideal load is 120,000 entries per team.
    # Give block 0 exactly value percent extra, shared evenly by blocks 1..5.
    block = N // 6
    target = [120000 + value * 1200] + [120000 - value * 240] * 5
    sizes = []
    for nz in target:
        sizes.extend((i + 1) * nz // block - i * nz // block for i in range(block))
    require([sum(sizes[i:i + block]) for i in range(0, N, block)] == target, "workload split")
    return sizes


def matrix(axis, value, step):
    # No RNG or third-party library is involved. The imbalance sweep moves
    # only row boundaries. The degree sweep changes the length of each prefix.
    sizes = lengths(axis, value)
    require(math.gcd(step, N) == 1 and max(sizes) < N, "columns must be unique in each row")
    require(17 * step % N != 1 and all(k * step % N != 1 for k in set(sizes)),
            "unintended translated rows")
    out = io.StringIO(newline="")
    out.write("%%MatrixMarket matrix coordinate pattern general\n")
    out.write(f"{N} {N} {sum(sizes)}\n")
    col = [str((j * step) % N + 1) + "\n" for j in range(N)]
    start = 0
    for i, k in enumerate(sizes):
        if axis == "degree":
            start = 17 * i % N
        prefix = str(i + 1) + " "
        for j in range(start, start + k):
            out.write(prefix + col[j % N])
        start = (start + k) % N
    return out.getvalue().encode("ascii")


def source_ids(core):
    src = core / "course-spmv"
    return {f: hashlib.sha256((src / f).read_bytes().replace(b"\r\n", b"\n")).hexdigest()
            for f in SOURCES}


def run(core, target):
    if target.exists():
        raise ValueError("refusing to overwrite " + str(target))
    def git(*args):
        return subprocess.check_output(["git", *args], cwd=core, text=True).strip()
    require(git("rev-parse", "HEAD") == STUDY and not git("status", "--porcelain", "--", "course-spmv"),
            "use a clean full checkout of " + STUDY)
    src = core / "course-spmv"
    sys.path.insert(0, str(src / "experiments"))
    import benchmark_matrix as driver
    require(Path(driver.__file__).resolve() == (src / SOURCES[-1]).resolve(), "wrong benchmark driver")
    require(tuple(driver.METHODS) == METHODS, "methods changed")
    meta = dict(core_revision=STUDY, sources=source_ids(core), platform=platform.platform(),
                cpu=platform.processor(), logical=os.cpu_count(), python=platform.python_version(),
                generator=hashlib.sha256(Path(__file__).read_bytes().replace(b"\r\n", b"\n")).hexdigest(),
                omp={k: os.environ[k] for k in ("OMP_PROC_BIND", "OMP_PLACES", "OMP_THREAD_LIMIT",
                     "OMP_WAIT_POLICY", "GOMP_CPU_AFFINITY") if k in os.environ})
    (src / "runs").mkdir(exist_ok=True)
    target.mkdir(parents=True, exist_ok=False)
    with TemporaryDirectory(dir=src / "runs") as tmp:
        exe, build = driver.compile_kernel(Path(tmp))
        meta.update(compiler=build["compiler"], flags=build["flags"],
                    started=datetime.now().astimezone().isoformat())
        with (target / "raw.csv").open("x", encoding="ascii", newline="") as raw, \
                (target / "inputs.csv").open("x", encoding="ascii", newline="") as inputs:
            writer = csv.writer(raw, lineterminator="\n")
            manifest = csv.writer(inputs, lineterminator="\n")
            writer.writerow(["axis", "level", "step"] + RAW)
            manifest.writerow(["axis", "level", "step", "sha256"])
            for axis, value, step in specs():
                data = matrix(axis, value, step)
                team = [1, 6] if axis == "degree" else [6]
                digest = hashlib.sha256(data).hexdigest()
                proc = subprocess.run([str(exe), "generated", *map(str, team)], input=data, cwd=tmp,
                                      stdout=subprocess.PIPE, check=True)
                rows, _ = driver.summarize(proc.stdout.decode("ascii"), team)
                manifest.writerow([axis, value, step, digest])
                for r in rows:
                    writer.writerow([axis, value, step] + [r[name] for name in RAW])
                print("PASS", axis, value, step, len(rows), "observations", flush=True)
        meta["finished"] = datetime.now().astimezone().isoformat()
    require(source_ids(core) == meta["sources"], "source changed while running")
    (target / "environment.json").write_bytes((json.dumps(meta, indent=2) + "\n").encode())
    verify(target, core, write=True)


def measurements(folder, regenerate):
    cases = list(specs())
    ids = pool.load(folder / "inputs.csv")
    require(len(ids) == len(cases) and len({v["sha256"] for v in ids}) == len(cases), "input count")
    for r, spec in zip(ids, cases):
        require((r["axis"], int(r["level"]), int(r["step"])) == spec, "input order")
        require(len(r["sha256"]) == 64 and int(r["sha256"], 16) >= 0, "input digest")
        if regenerate:
            require(hashlib.sha256(matrix(*spec)).hexdigest() == r["sha256"], "matrix " + str(spec))
    samples = defaultdict(dict)
    with (folder / "raw.csv").open(encoding="ascii", newline="") as stream:
        reader = csv.DictReader(stream)
        require(reader.fieldnames == ["axis", "level", "step"] + RAW, "wrong input columns")
        for axis, value, step in cases:
            nnz = N * (value if axis == "degree" else 12)
            for nt in ([1, 6] if axis == "degree" else [6]):
                for trial in range(12):
                    for pos in range(6):
                        method = METHODS[(trial // 2 + (5 - pos if trial % 2 else pos)) % 6]
                        r = next(reader, None)
                        require(r is not None and None not in r and None not in r.values(), "incomplete data")
                        exp = [axis, value, step, N, N, nnz, nt, method, trial + 1, 3]
                        require(list(r.values())[:10] == list(map(str, exp)), f"order or shape at {exp}")
                        ms, error = float(r["ms"]), float(r["max_abs_error"])
                        require(0 < ms < math.inf and 0 <= error <= 1e-10, "timing or validation")
                        samples[axis, value, nt, step][trial, method] = ms
        require(next(reader, None) is None, "extra data")
    return samples


def summarize(samples):
    for (axis, v, nt, step), block in sorted(samples.items()):
        alt = "nnz" if axis == "imbalance" else "avx2"
        enabled = v > 15 if axis == "imbalance" else v >= 16
        expected = alt if enabled else "rows"
        def ratios(a, b):
            return [block[t, a] / block[t, b] for t in range(12)]
        gain = ratios("rows", alt)
        control = ratios(expected, "adaptive")
        yield dict(axis=axis, level=v, threads=nt, step=step, alternative=alt, expected=expected,
                   baseline_ms=median(block[t, "rows"] for t in range(12)),
                   alternate_ms=median(block[t, alt] for t in range(12)),
                   rows_over_alternative=median(gain), wins=sum(x > 1 for x in gain),
                   rows_over_adaptive=median(ratios("rows", "adaptive")),
                   same_path_over_adaptive=median(control))


def grouped(detail):
    cases = defaultdict(list)
    for row in detail:
        cases[row["axis"], row["level"], row["threads"]].append(row)
    for (axis, value, nt), rows in sorted(cases.items()):
        require([r["step"] for r in rows] == list(STEPS), "stride coverage")
        by_stride = [r["rows_over_alternative"] for r in rows]
        yield dict(axis=axis, level=value, threads=nt, expected=rows[0]["expected"],
                   **{f"step_{r['step']}": r["rows_over_alternative"] for r in rows},
                   rows_over_alternative=median(by_stride),
                   wins=sum(r["wins"] for r in rows), faster_strides=sum(x > 1 for x in by_stride),
                   rows_over_adaptive=median(r["rows_over_adaptive"] for r in rows),
                   same_path_over_adaptive=median(r["same_path_over_adaptive"] for r in rows))


def verify(folder=DATA, core=None, write=False, regenerate=False):
    env = json.loads((folder / "environment.json").read_text(encoding="utf-8"))
    require(env["core_revision"] == STUDY and set(env["sources"]) == set(SOURCES),
            "source snapshot")
    require(env["generator"] == hashlib.sha256(Path(__file__).read_bytes().replace(b"\r\n", b"\n")).hexdigest(),
            "generator hash")
    require(datetime.fromisoformat(env["finished"]) > datetime.fromisoformat(env["started"]),
            "sweep schedule")
    if core is not None:
        require(source_ids(core) == env["sources"], "sweep source differs")
    blocks = measurements(folder, regenerate)
    detail = list(summarize(blocks))
    combined = list(grouped(detail))
    require(len(blocks) == 108 and len(combined) == 36, "sweep shape")
    for filename, rows in (("by-stride.csv", detail), ("summary.csv", combined)):
        data = csv_table(rows)
        p = folder / filename
        if write:
            with p.open("xb") as f:
                f.write(data)
        require(p.read_bytes().replace(b"\r\n", b"\n") == data, "sweep " + filename)
    print("PASS  69 generated matrices, 7,776 timings, 108 cases and 36 threshold comparisons")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--core", type=Path, help="local core for optional source checks or new measurement")
    cli.add_argument("--measure", type=Path, help="new directory, requires --core and a C++ compiler")
    cli.add_argument("--regenerate-inputs", action="store_true", help="rebuild all inputs in RAM to check digests")
    cli.add_argument("--archive", type=Path, default=DATA, help="check an existing experiment")
    args = cli.parse_args()
    if args.measure:
        if not args.core or args.regenerate_inputs or args.archive != DATA:
            cli.error("run --measure NEW --core PATH as a separate step")
        run(args.core.resolve(), args.measure.resolve())
    else:
        verify(args.archive, args.core, regenerate=args.regenerate_inputs)
