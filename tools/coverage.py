"""Summarize all equally weighted inputs while keeping the later recheck separate."""
import argparse
from datetime import datetime
import hashlib
import json
from statistics import geometric_mean, median

import aggregate_runs as pool
from chart import Chart, MAIN, MUTED, FAINT
import verify_submission as base

DEST = pool.data / "coverage"
RECHECK = DEST / "recheck"
ARCHIVE = pool.archive + [pool.ext / "full", pool.data / "release"]
THREADS = (1, 2, 4, 6, 12)
CASES = [
    ("stencil27", "27-point grid"), ("email-EuAll", "email-EuAll"),
    ("mac_econ_fwd500", "mac_econ_fwd500"),
    *[(f"{kind}_{k}", f"{kind.capitalize()}  k = {k}")
      for kind in ("clustered", "uniform", "shuffled") for k in (4, 12, 24)]
]
require = base.require


def validate_recheck():
    def read(d):
        return json.loads((d / "environment.json").read_text(encoding="utf-8"))
    public, new = read(ARCHIVE[-1]), read(RECHECK)
    require(datetime.fromisoformat(new["started"]) > datetime.fromisoformat(public["started"]),
            "recheck chronology")
    require({k: v for k, v in new.items() if k != "started"} ==
            {k: v for k, v in public.items() if k != "started"}, "recheck software or hardware")
    def digest(d):
        return hashlib.sha256((d / "raw.csv").read_bytes()).digest()
    require(digest(RECHECK) not in {digest(d) for d in ARCHIVE}, "duplicated recheck")
    for f in ("inputs.txt", "kernel_tests.txt", "matrix_tests.txt"):
        require((RECHECK / f).read_text(encoding="utf-8").replace("\\", "/") ==
                (ARCHIVE[-1] / f).read_text(encoding="utf-8").replace("\\", "/"), f)
    base.calibrations(RECHECK)
    base.verify_run(RECHECK, base.read_plans())


def classify(plan):
    if int(plan["panel16_rows"]) + int(plan["panel4_rows"]):
        return "panel"
    paths = []
    if int(plan["repartitioned"]):
        paths.append("nnz")
    if int(plan["gather_rows"]):
        paths.append("gather")
    return "+".join(paths) or "rows"


def detail():
    runs = pool.load_all(ARCHIVE)
    extra = pool.load_all([RECHECK])[0]
    plans = {(p["matrix"], int(p["threads"])): p for p in pool.load(ARCHIVE[-1] / "plan.csv")}
    table = {(p["matrix"], int(p["threads"])): p for p in pool.load(pool.data / "nine-runs.csv")
             if p["baseline"] == "rows"}
    require(len(table) == len(plans) == 60, "expected twelve inputs and five thread counts")
    for name, _ in CASES:
        for nt in THREADS:
            key = name, nt
            record = table[key]

            def speed(run, calls=0):
                def cost(method):
                    data = run[name, nt, method]
                    hot = float(data["median_ms"])
                    return hot * calls + float(data["plan_us"]) / 1000 if calls else hot
                return cost("rows") / cost("adaptive")

            values = [speed(r) for r in runs]
            cols = ("min", "q1", "median", "q3", "max", "wins")
            stats = dict(zip(cols, pool.stats(values)))
            require(all(float(record[k]) == v for k, v in stats.items()), "contrast " + str(key))
            delayed = {f"estimated_{n}": median(speed(r, n) for r in runs) for n in (1, 2, 5, 10, 50, 100)}
            yield dict(matrix=name, threads=nt, path=classify(plans[key]),
                       **stats, **delayed, separate_recheck=speed(extra))


def aggregate(rows):
    for nt in (*THREADS, "all"):
        group = [v for v in rows if nt == "all" or v["threads"] == nt]
        med = [row["median"] for row in group]
        # The geometric mean describes equally weighted ratios, not a workload
        # that concatenates the execution time of different inputs.
        yield dict(threads=nt, inputs=len(med), faster=sum(x > 1 for x in med),
                   all_nine=sum(v["wins"] == 9 for v in group),
                   q1_above_one=sum(v["q1"] > 1 for v in group),
                   median=median(med), geomean=geometric_mean(med),
                   geomean_no_grid=geometric_mean(v["median"] for v in group if v["matrix"] != "stencil27"),
                   first_geomean=geometric_mean(v["estimated_1"] for v in group),
                   worst=min(med), best=max(med))


def path_table(rows):
    for path in ("rows", "gather", "nnz", "nnz+gather", "panel"):
        subset = [x for x in rows if x["path"] == path]
        consistent = [x for x in subset if x["wins"] == 9]
        values = [x["median"] for x in subset]
        yield dict(path=path, count=len(subset), nine_wins=len(consistent),
                   confirmed=sum(x["separate_recheck"] > 1 for x in consistent),
                   low=min(values), median=median(values), high=max(values))


def boundary_table():
    plans = pool.load(ARCHIVE[-1] / "plan.csv")
    by_rho = [(float(x["initial_rho"]), int(x["repartitioned"])) for x in plans]
    # Scan decisions override ordinary gather, so omit the grid for this check.
    by_degree = [(int(x["nnz"]) / int(x["rows"]), int(x["gather_rows"]) > 0)
                 for x in plans if x["matrix"] != "stencil27"]
    for rule, v, samples in (("rho_gt", 1.15, by_rho), ("mean_nnz_ge", 16, by_degree)):
        off = max(a for a, flag in samples if not flag)
        on = min(a for a, flag in samples if flag)
        require(off < v < on, "unexpected threshold arithmetic")
        yield dict(rule=rule, threshold=v, largest_off=off, smallest_on=on, observations=len(samples))


def plot(rows):
    c = Chart(1100, 788, "SpMV | nine-run speedups",
              "Each row is one input. Five thread counts, six-thread wins, and the six-thread execution path.")
    c.label(34, 39, "SpMV   /   NINE RUNS     •     12 INPUTS     •     5 THREAD COUNTS", 15, MAIN, 650)
    c.label(34, 82, "Where does the adaptive kernel help?", 33, weight=700)
    c.label(34, 113, "Median of paired baseline / adaptive ratios. Higher is faster. Planning time is excluded.", 18, MUTED)
    c.label(34, 157, "Input", 17, MUTED, 600)
    for i, nt in enumerate(THREADS):
        c.label(278 + i * 105, 157, f"{nt}T", 17, MAIN if nt == 6 else MUTED, 700, "middle")
    c.label(822, 157, "6T wins", 17, MUTED, 600, "middle")
    c.label(903, 157, "6T path", 17, MUTED, 600)
    table = {(r["matrix"], r["threads"]): r for r in rows}
    for i, (name, label) in enumerate(CASES):
        y = 173 + i * 40 + (i // 3) * 10
        c.label(34, y + 24, label, 17, weight=600 if i < 3 else 400)
        for j, nt in enumerate(THREADS):
            c.cell(226 + j * 105, y, 105, table[name, nt]["median"])
        row = table[name, 6]
        c.label(822, y + 24, f'{row["wins"]} / 9', 17, MAIN if row["wins"] == 9 else MUTED, 600, "middle")
        c.label(903, y + 24, row["path"], 17, MUTED)
    c.bar(34, 697, 1032, 1, FAINT)
    c.legend(34, 731)
    c.label(34, 766, "The shaded bands are descriptive. An identical scalar path can still produce a ratio above or below 1.", 16, MUTED)
    return c.render()


def csv_table(rows):
    return pool.render([{k: format(v, ".12g") if isinstance(v, float) else v for k, v in row.items()}
                        for row in rows])


def verify(write=False):
    validate_recheck()
    rows = list(detail())
    totals = list(aggregate(rows))
    for name, data in [("by-input.csv", csv_table(rows)), ("by-threads.csv", csv_table(totals)),
                       ("by-path.csv", csv_table(path_table(rows))),
                       ("boundaries.csv", csv_table(boundary_table())), ("coverage.svg", plot(rows))]:
        path = DEST / name
        if write:
            path.write_bytes(data)
        require(path.read_bytes().replace(b"\r\n", b"\n") == data, "recompute " + name)
    print("PASS  60 input/thread contrasts and separate clean-clone recheck (6,100 timings)")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--write", action="store_true", help="replace only the derived CSV and SVG tables")
    verify(cli.parse_args().write)
