"""Recalculate every published result. Uses Python 3.9+ standard library only.

Default mode is read-only, works with an offline clone of spmv-materials.
Use --write-summary only when rebuilding the five-run derived CSV.
"""
import argparse
import csv
from collections import defaultdict
from datetime import datetime
import hashlib
from io import StringIO
import json
import math
from pathlib import Path
from statistics import median

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "results"
EXTRA = DATA / "replication"
T = (1, 2, 4, 6, 12)
METHODS = ("rows", "nnz", "avx2", "nnz_avx2", "adaptive")
DIMS = {
    "stencil27": (64**3, (3*64-2)**3),
    "email-EuAll": (265214, 420045),
    "mac_econ_fwd500": (206500, 1273389),
    **{f"{pattern}_{k}": (240000, 240000*k)
       for k in (4, 12, 24) for pattern in ("uniform", "shuffled", "clustered")},
}
INPUT_SHA = {
    "mac_econ_fwd500": "af42fcc1e72ef6c470ed247358cd7dd19dcf4d3e05acd354087717b66abc1684",
    "email-EuAll": "45b93a767f37105dee48d6ba0689a27b34458139239d1a309d4f5cc1e0834344",
}
ORIGINAL = "c3a1ea3638d89952a5e263599b0b10e7a8275540"
OFFLINE = "1fa1c11369265df70adebc51f00e50954a267f33"
REFERENCE = "114602d458d1034faa52b71e4c15aba9b3a17698"
SOURCE_TREE = "86497367f54e6eea035d03179882dac56b741837"
FOLDERS = [DATA/"main", DATA/"repeat"] + [EXTRA/f"{i:02d}" for i in range(1, 6)]


def require(ok, context):
    if not ok:
        raise ValueError(str(context))


def read_csv(path):
    with path.open(encoding="utf8", newline="") as stream:
        reader = csv.DictReader(stream)
        require(reader.fieldnames and len(set(reader.fieldnames)) == len(reader.fieldnames),
                f"{path}: missing or duplicate column")
        for n, row in enumerate(reader, 2):
            require(None not in row and None not in row.values(), f"{path}:{n}: malformed row")
            yield row


def unique(path, key, expected):
    table = {}
    for row in read_csv(path):
        k = key(row)
        require(k not in table, f"{path}: duplicate {k}")
        table[k] = row
    require(table.keys() == expected, f"{path}: grid mismatch {expected ^ table.keys()}")
    return table


def same(value, expected, where):
    x = float(value)
    require(math.isfinite(x) and math.isclose(x, expected, rel_tol=2e-10, abs_tol=1e-25),
            f"{where}: observed {x}, recomputed {expected}")


def read_plans():
    cases = {(m, t) for m in DIMS for t in T}
    plans = unique(EXTRA/"plan.csv", lambda r: (r["matrix"], int(r["threads"])), cases)
    for (m, t), p in plans.items():
        n, z = DIMS[m]
        where = f"plan.csv {m} {t}"
        require((int(p["rows"]), int(p["nnz"])) == (n, z), where + " dimensions")
        for col, ratio in (("equal_row_nnz", "initial_rho"), ("adaptive_nnz", "adaptive_rho")):
            loads = list(map(int, p[col].split("|")))
            require(len(loads) == t and min(loads) >= 0 and sum(loads) == z, where + " " + col)
            same(p[ratio], max(loads)*t/z, where + " " + ratio)
        balance = float(p["initial_rho"]) > 1.15
        require(int(p["repartitioned"]) == balance, where + " threshold")
        require(balance or p["adaptive_nnz"] == p["equal_row_nnz"], where + " partition")
        a, b, g, s, shared = [int(p[c]) for c in
                              ("panel16_rows", "panel4_rows", "gather_rows",
                               "scalar_only_rows", "shared_nnz")]
        require(min(a, b, g, s, shared) >= 0 and a+b+g+s == n and a % 16 == b % 4 == 0,
                where + " coverage")
        require(a+b <= shared <= z and (a+b > 0) == (shared > 0) == (m == "stencil27"),
                where + " shared rows")
        require(not (g and shared), where + " inconsistent vector paths")
    return plans


def metadata(folder):
    meta = json.loads((folder/"environment.json").read_text(encoding="utf8"))
    extra = folder.parent == EXTRA
    expect = OFFLINE if extra else ORIGINAL
    require(meta["core_revision"] == expect and meta["upstream"] == REFERENCE,
            f"{folder}: incorrect revision")
    require(meta["command_args"] == {"quick": False, "hpcg": True}, f"{folder}: mode")
    if extra:
        require(meta["course_source_modified"] is False and meta["upstream_src_tree"] == SOURCE_TREE,
                f"{folder}: source tree")
    hashes = (folder/"inputs.txt").read_text(encoding="utf8").splitlines()
    for stem, sha in INPUT_SHA.items():
        matches = [line.split() for line in hashes if line.startswith("Verified ") and
                   line.replace("\\", "/").split()[1].endswith("/" + stem + ".mtx")]
        require(len(matches) == 1 and matches[0][-1] == sha, f"{folder}: input hash {stem}")
    tests = {"kernel_tests.txt": "PASS: 35 matrices x 3 thread counts x 5 kernels = 525 comparisons",
             "matrix_tests.txt": "PASS: CSR validation, Matrix Market, synthetic, stencil, SuiteSparse inputs"}
    for name, message in tests.items():
        require((folder/name).read_text(encoding="utf8").strip() == message, f"{folder}: {name}")
    return meta


def calibrations(folder):
    raw = unique(folder/"calibration.csv", lambda r: (int(r["threads"]), int(r["trial"])),
                 {(t, r) for t in T for r in range(1, 8)})
    peaks = unique(folder/"peaks.csv", lambda r: int(r["threads"]), set(T))
    for t in T:
        def center(key):
            values = [float(raw[t, r][key]) for r in range(1, 8)]
            require(all(math.isfinite(v) and v > 0 for v in values), f"{folder}: {key} at {t}")
            return sorted(values)[3]
        bw, fma = center("bandwidth_GBs"), center("compute_GFLOPs")
        for field, expected in (("triad_GBs", bw), ("fma_GFLOPs", fma), ("ridge_flop_per_byte", fma/bw)):
            same(peaks[t][field], expected, f"{folder} {t} {field}")
    return peaks


def key(row):
    return row["matrix"], int(row["threads"]), row["method"]


def verify_run(folder, plans):
    """Use explicit inclusive interpolation for 20 samples, independent of summarize.py."""
    expected = {(m, t, v) for (m, t) in plans for v in METHODS}
    expected.update(("stencil27", t, "hpcg") for t in T)
    summary = unique(folder/"summary.csv", key, expected)
    grouped = defaultdict(list)
    for r in read_csv(folder/"raw.csv"):
        grouped[key(r)].append(r)
    require(grouped.keys() == expected, f"{folder}: missing or extra timing series")
    quantiles = {}
    for k, rows in grouped.items():
        m, t, method = k
        n, nz = DIMS[m]
        p = plans[m, t]
        loc = f"{folder.name} {k}"
        require(sorted(int(r["trial"]) for r in rows) == list(range(1, 21)), loc + " trial ids")
        base = rows[0]
        require((int(base["rows"]), int(base["cols"]), int(base["nnz"])) == (n, n, nz),
                loc + " size")
        same(base["rho"], float(p["initial_rho"]), loc + " rho")
        balanced = method in ("nnz", "nnz_avx2") or (method == "adaptive" and int(p["repartitioned"]))
        vector = method in ("avx2", "nnz_avx2") or (method == "adaptive" and
                                                (nz >= 16*n or m == "stencil27"))
        shared = method == "adaptive" and m == "stencil27"
        for field, value in (("balanced", balanced), ("simd", vector), ("shared_rows", shared)):
            require(int(base[field]) == value, loc + " " + field)
        values = []
        for r in rows:
            ms = float(r["ms"])
            require(math.isfinite(ms) and ms > 0 and int(r["batch"]) == 3, loc + " sample")
            values.append(ms)
            require(all(r[c] == base[c] for c in base if c not in ("ms", "trial")),
                    loc + " inconsistent metadata")
        values.sort()
        # Percentiles lie at 4.75, 9.5 and 14.25 in the zero-indexed sorted series.
        quantiles[k] = ((values[4]+3*values[5])/4, (values[9]+values[10])/2,
                        (3*values[14]+values[15])/4)
        for col in ("rows", "cols", "nnz", "rho", "balanced", "simd", "shared_rows",
                    "plan_us", "max_abs_error"):
            require(float(base[col]) >= 0, loc + " " + col)
            same(summary[k][col], float(base[col]), loc + " " + col)
    for (m, t, v), row in summary.items():
        n, nz = DIMS[m]
        q1, mid, q3 = quantiles[m, t, v]
        traffic = 12*nz + 4*(n+1) + 16*n   # all 12 input matrices are square
        fields = dict(q1_ms=q1, median_ms=mid, q3_ms=q3, vs_rows=quantiles[m, t, "rows"][1]/mid,
                      same_method_scaling=quantiles[m, 1, v][1]/mid, GFLOPs=2*nz/(mid*1e6),
                      effective_GBs=traffic/(mid*1e6), AI=2*nz/traffic, density=nz/(n*n))
        for col, val in fields.items():
            same(row[col], val, f"{folder.name} {m} {t} {v} {col}")
    return summary


def comparison(runs):
    results = []
    for m in DIMS:
        for t in T:
            series = [float(s[m, t, "adaptive"]["vs_rows"]) for s in runs]
            result = dict(matrix=m, threads=t, **{f"run_{i:02d}": v for i, v in enumerate(series, 1)},
                          min_vs_rows=min(series), median_vs_rows=median(series),
                          max_vs_rows=max(series), faster_runs=sum(v > 1 for v in series))
            for v in ("rows", "adaptive", "hpcg"):
                samples = [float(s[m, t, v]["median_ms"]) for s in runs if (m, t, v) in s]
                result[f"median_{v}_ms"] = median(samples) if samples else ""
            ratios = [float(s[m, t, "hpcg"]["median_ms"])/float(s[m, t, "adaptive"]["median_ms"])
                      for s in runs if (m, t, "hpcg") in s]
            for name, fn in (("min", min), ("median", median), ("max", max)):
                result[name + "_vs_hpcg"] = fn(ratios) if ratios else ""
            results.append(result)
    return results


def check_archive(write_summary=False):
    plans = read_plans()
    summaries, hashes, times, peaks, meta = [], set(), [], [], []
    for d in FOLDERS:
        info = metadata(d)
        meta.append(info)
        times.append(datetime.fromisoformat(info["started"]))
        hashes.add(hashlib.sha256((d/"raw.csv").read_bytes()).hexdigest())
        peaks.append(calibrations(d))
        summaries.append(verify_run(d, plans))
        print(f"PASS {d.relative_to(ROOT).as_posix()}: 305 configurations, 6100 samples, 35 calibration pairs")
    require(len(hashes) == len(FOLDERS), "duplicate experiment data")
    require(times == sorted(set(times)), "incorrect start times or experiment order")
    for field in ("compiler", "flags", "cpu", "logical_cores", "omp", "system", "python"):
        require(all(f[field] == meta[0][field] for f in meta[1:]), f"Environment changed: {field}")
    table = comparison(summaries[2:])
    out = StringIO(newline="")
    writer = csv.DictWriter(out, fieldnames=table[0].keys(), lineterminator="\n")
    writer.writeheader()
    writer.writerows(table)
    target = EXTRA/"summary.csv"
    if write_summary:
        target.write_bytes(out.getvalue().encode("utf8"))
    saved = unique(target, lambda r: (r["matrix"], int(r["threads"])), set(plans))
    for r in table:
        s = saved[r["matrix"], r["threads"]]
        require(s.keys() == r.keys(), "replication summary columns")
        for name, value in r.items():
            if name == "matrix" or value == "":
                require(value == s[name], "replication summary " + name)
            else:
                same(s[name], value, f"replication summary {r['matrix']} {r['threads']} {name}")
    print("PASS 7 runs, 2135 configuration summaries, 42700 timings, 245 calibration pairs, 60 plans")
    return plans, meta, summaries, peaks, table


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write-summary", action="store_true",
                        help="regenerate only results/replication/summary.csv from the five extra runs")
    args = parser.parse_args()
    check_archive(args.write_summary)
