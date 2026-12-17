"""Recompute the secondary experiment from its raw paired observations, offline."""
import argparse
from collections import Counter, defaultdict
from datetime import datetime
import hashlib
import json
import math
from pathlib import Path
from statistics import median, quantiles

from chart import Chart, MAIN, MUTED, FAINT
from coverage import csv_table
import verify_submission as base

STUDY = "2879ce72d3466de75c8d1d34843151e174e59175"
LEVELS = (0, 10, 20, 30, 40, 50, 70, 100)
SEEDS = (313, 419, 547, 617, 733)
FIXED = ("stencil27", "email-EuAll", "mac_econ_fwd500")
METHODS = ("rows", "current", "repeat", "scan", "candidate")
COUNTS = (1, 10, 50)
DATA = Path(__file__).resolve().parents[1] / "results" / "reuse"
require = base.require


BATCHES = (DATA, DATA / "repeat2", DATA / "repeat3")


def metadata(core=None, folder=DATA):
    env = json.loads((folder / "environment.json").read_text(encoding="utf-8"))
    require(env["mode"] == "full" and env["core_revision"] == STUDY and env["modified"] is False,
            "study must refer to the clean, registered revision")
    require(env["input_sha256"] == base.INPUT_SHA and env["threads"] == 6 and
            env["cpus"] == "0,2,4,6,8,10" and env["trials"] == 10 and
            env["warmups"] == 3 and env["calls"] == list(COUNTS), "study settings")
    require(datetime.fromisoformat(env["started"]) < datetime.fromisoformat(env["finished"]),
            "study chronology")
    require(env["flags"] == ["-O3", "-std=c++17", "-march=native", "-fopenmp", "-Isrc", "-static"],
            "study compiler flags")
    files = {"src/kernels.hpp", "src/matrix.hpp"} | {
        "studies/reuse/" + name for name in ("analyze.py", "bench.cpp", "experiment.hpp", "study.py", "team.hpp")}
    require(set(env["source_sha256"]) == files, "study source list")
    if core is not None:
        for file in files:
            data = (core / "course-spmv" / file).read_bytes().replace(b"\r\n", b"\n")
            require(hashlib.sha256(data).hexdigest() == env["source_sha256"][file], "study source " + file)

    return env


def cases():
    return [("controlled", p, s) for p in LEVELS for s in SEEDS] + [(name, -1, 0) for name in FIXED]


def key(row):
    return row["matrix"], int(row["percent"]), int(row["seed"]), int(row["calls"])


def verify_blocks(folder):
    keys = {(*case, n) for case in cases() for n in COUNTS}
    fields = ("matrix,percent,seed,rows,nnz,calls,trial,slot,method,hits,available,scanned,"
              "shared_rows,max_scaled_error,total_ms").split(",")
    elapsed, positions, hits = defaultdict(dict), defaultdict(Counter), {}
    for i, r in enumerate(base.read_csv(folder / "raw.csv"), 2):
        k = key(r)
        name, pct, seed, n = k
        what = f"{folder.name}/raw.csv line {i}"
        require(list(r) == fields and k in keys, what + " schema or case")
        trial, slot, m = int(r["trial"]), int(r["slot"]), r["method"]
        require(1 <= trial <= 10 and 1 <= slot <= 5 and m in METHODS and
                (trial, m) not in elapsed[k], what + " trial")
        pos = (trial, slot)
        require(positions[k][pos] == 0, what + " duplicate position")
        positions[k][pos] += 1
        positions[k][m, slot] += 1
        dims = (192000, 2304000) if name == "controlled" else base.DIMS[name]
        available = 1920 * pct if name == "controlled" else (245756 if name == "stencil27" else 0)
        require((int(r["rows"]), int(r["nnz"])) == dims and int(r["available"]) == available,
                what + " dimensions")
        h = int(r["hits"])
        require(hits.setdefault(k[:3], h) == h and 0 <= h <= 67, what + " hits")
        require((available or h == 0) and (name != "stencil27" or h == 62), what + " control")
        gate = {"rows": 68, "current": 34, "repeat": 34, "scan": 0,
                "candidate": {1: 68, 10: 23, 50: 14}[n]}[m]
        require(int(r["scanned"]) == int(h >= gate) and
                int(r["shared_rows"]) == (available if h >= gate else 0), what + " selected plan")
        t, e = float(r["total_ms"]), float(r["max_scaled_error"])
        require(0 < t < math.inf and 0 <= e <= 1e-10, what + " time or numerical error")
        elapsed[k][trial, m] = t
    require(set(elapsed) == keys, "missing cases")
    summaries = base.unique(folder / "summary.csv", key, keys)
    for k in sorted(keys):
        b = elapsed[k]
        require(len(b) == 50 and all(positions[k][m, s] == 2 for m in METHODS for s in range(1, 6)),
                "unbalanced timing positions")
        record = summaries[k]
        h = hits[k[:3]]
        require(int(record["hits"]) == h and int(record["current_scan"]) == (h >= 34)
                and int(record["candidate_scan"]) == (h >= {1: 68, 10: 23, 50: 14}[k[3]]),
                "selection summary")
        for m in METHODS:
            base.same(record[m + "_ms"], median(b[i, m] for i in range(1, 11)), f"{k} {m}")
        for a, c in (("current", "candidate"), ("current", "scan"), ("current", "repeat"),
                     ("rows", "candidate"), ("rows", "current")):
            paired = sorted(b[t, a] / b[t, c] for t in range(1, 11))
            base.same(record[a + "_over_" + c], (paired[4] + paired[5]) / 2, f"{k} ratio")
            if (a, c) == ("current", "candidate"):
                base.same(record["q1"], .75 * paired[2] + .25 * paired[3], f"{k} Q1")
                base.same(record["q3"], .25 * paired[6] + .75 * paired[7], f"{k} Q3")
                require(int(record["candidate_wins"]) == sum(x > 1 for x in paired), "win count")
    return summaries, elapsed


def groups(summaries, elapsed):
    inputs = [("controlled", p, SEEDS) for p in LEVELS] + [(name, -1, [0]) for name in FIXED]
    for name, pct, seeds in inputs:
        for n in COUNTS:
            keys = [(name, pct, s, n) for s in seeds]
            part = [summaries[k] for k in keys]
            result = dict(matrix=name, percent=pct, calls=n, cases=len(keys),
                          hits_min=min(int(v["hits"]) for v in part),
                          hits_max=max(int(v["hits"]) for v in part))
            for field in ("current_scan", "candidate_scan", "candidate_wins"):
                result[field] = sum(int(v[field]) for v in part)
            for field in ("current_over_candidate", "current_over_repeat", "current_over_scan",
                          "rows_over_candidate", "rows_over_current"):
                # Independent reconstruction above uses every raw observation.
                # Give each seed exactly one vote in this descriptive table.
                result[field] = median(float(v[field]) for v in part)
            a = [float(v["current_over_candidate"]) for v in part]
            result.update(cases_faster=sum(r > 1 for r in a), min_case=min(a), max_case=max(a))
            control = [elapsed[k][i, "current"] / elapsed[k][i, "repeat"]
                       for k in keys for i in range(1, 11)]
            q1, _, q3 = quantiles(control, n=4, method="inclusive")
            result.update(aa_pair_q1=q1, aa_pair_q3=q3)
            yield result


def combine(batches):
    """Preserve process-level variation. Repeated seeds are not additional matrices."""
    keys = ("matrix", "percent", "calls", "cases", "hits_min", "hits_max", "current_scan", "candidate_scan")
    comparisons = ("current_over_candidate", "current_over_repeat", "current_over_scan",
                   "rows_over_candidate", "rows_over_current")
    require(len(batches) == 3 and all(len(batch) == 33 for batch in batches), "expected three full batches")
    for rows in zip(*batches):
        out = {k: rows[0][k] for k in keys}
        require(all(all(row[k] == out[k] for k in keys) for row in rows), "different groups")
        for i, row in enumerate(rows, 1):
            out[f"batch{i}"] = row["current_over_candidate"]
        for field in comparisons:
            out[field] = median(r[field] for r in rows)
        aa = [r["current_over_repeat"] for r in rows]
        out.update(aa_min=min(aa), aa_max=max(aa),
                   candidate_wins=sum(r["candidate_wins"] for r in rows), total_pairs=30 * out["cases"],
                   batches_faster=sum(r["current_over_candidate"] > 1 for r in rows))
        yield out


def plot(rows):
    c = Chart(1120, 736, "SpMV | planning and reuse", "Three policies compared to the same current implementation.")
    c.label(34, 39, "SpMV   /   SETUP + N CALLS     •     6 PINNED THREADS     •     3 BATCHES", 15, MAIN, 650)
    c.label(34, 78, "How much does the reuse count matter?", 32, weight=700)
    c.label(34, 111, "Current time divided by each alternative. Above 1 means the alternative is faster.", 18, MUTED)
    c.label(34, 177, "Input", 17, MUTED, 600)
    fields = ("current_over_candidate", "current_over_scan", "current_over_repeat")
    groups = ("Candidate", "Always scan", "Identical code (A/A)")
    for j, label in enumerate(groups):
        x = 208 + j * 297
        c.label(x + 141, 146, label, 18, MAIN if j == 0 else MUTED, 700, "middle")
        for k, n in enumerate(COUNTS):
            c.label(x + k * 94 + 47, 177, f"N = {n}", 16, MUTED, 600, "middle")
    indexed = {(r["matrix"], r["percent"], r["calls"]): r for r in rows}
    cases_ = [("controlled", p, f"{p}% reusable") for p in LEVELS]
    cases_.extend(zip(FIXED, [-1] * 3, ["27-point grid", "email-EuAll", "mac_econ_fwd500"]))
    for i, (name, p, label) in enumerate(cases_):
        y = 189 + i * 39 + (10 if i >= 8 else 0)
        c.label(34, y + 24, label, 17, weight=600 if i >= 8 else 400)
        for j, key_ in enumerate(fields):
            for k, n in enumerate(COUNTS):
                c.cell(208 + j * 297 + k * 94, y, 94, indexed[name, p, n][key_])
    c.bar(34, 641, 1052, 1, FAINT)
    c.legend(34, 675)
    c.label(34, 711, "Medians over 10 paired trials, then across five seeds, then across three batches. Fixed inputs use one case.", 16, MUTED)
    return c.render()


def verify(core=None, write=False):
    batches, per_batch, digests = [], [], set()
    args, last = None, None
    for batch, folder in enumerate(BATCHES, 1):
        env = metadata(core, folder)
        start, finish = (datetime.fromisoformat(env.pop(k)) for k in ("started", "finished"))
        require(last is None or start > last, "overlapping batches")
        require(args is None or env == args, "batch environment changed")
        last, args = finish, env
        digests.add(hashlib.sha256((folder / "raw.csv").read_bytes()).digest())
        summaries, elapsed = verify_blocks(folder)
        blocks = list(groups(summaries, elapsed))
        batches.append(blocks)
        per_batch.extend(dict(batch=batch, **r) for r in blocks)
    require(len(digests) == 3, "repeated batch data")
    rows = list(combine(batches))
    for name, data in (("per-batch.csv", csv_table(per_batch)), ("by-coverage.csv", csv_table(rows)),
                       ("reuse.svg", plot(rows))):
        p = DATA / name
        if write:
            p.write_bytes(data)
        require(p.read_bytes().replace(b"\r\n", b"\n") == data, name + " differs")
    print("PASS  3 batches, 43 cases each, 19,350 intervals, 387 paired comparisons and 33 grouped rows")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--write", action="store_true", help="regenerate group table and chart")
    cli.add_argument("--core", type=Path, help="local course branch for source hash checks")
    args = cli.parse_args()
    verify(args.core, args.write)
