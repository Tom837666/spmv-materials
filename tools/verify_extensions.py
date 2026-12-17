"""Recompute the independent feature experiments and validate GitHub merge records."""
import csv
import hashlib
import json
import math
from pathlib import Path
import re
from statistics import median
from datetime import datetime, timedelta, timezone

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT/"results"/"extensions"


def check(test, message):
    if not test:
        raise ValueError(message)


def table(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def verify_prs():
    ledger = table(DATA/"pull_requests.csv")
    github = json.loads((DATA/"github.json").read_text(encoding="utf-8"))
    check(github["slug"] == "Tom837666/spmv-core" and github["private"] is False, "repository")
    check(len(ledger) == len(github["pulls"]) == 6, "PR count")
    for n, (row, p) in enumerate(zip(ledger, github["pulls"]), 1):
        check(int(row["number"]) == p["number"] == n, "PR number")
        check(row["href"] == p["html_url"] == f"https://github.com/Tom837666/spmv-core/pull/{n}", "link")
        check(row["head"] == p["head"] and row["merge"] == p["merge_commit_sha"], "commit")
        check(p["merged"] and p["state"] == "closed" and p["base_ref"] == "main", "PR state")
        check(p["parents"] == [p["base"], p["head"]], "merge parents")
        check(p["tree"] == p["tested_tree"] and re.fullmatch("[0-9a-f]{40}", p["tree"]), "tested code")
        when = datetime.fromisoformat(p["merged_at"].replace("Z", "+00:00"))
        check(row["at"] == when.astimezone(timezone(timedelta(hours=8))).strftime("%Y-%m-%d %H:%M:%S"), "time")
        if n > 1:
            check(p["base"] == ledger[n-2]["merge"], "main history")
    check(ledger[-1]["merge"] == github["main"], "last merge")
    print("PASS  6 recorded internal merges and their tested trees")


def verify_long():
    for base, prefix in (("split-pilot", "long_rows_"), ("split-original", ""), ("split-integration", "")):
        raw = table(DATA/base/(prefix+"raw.csv"))
        summary = table(DATA/base/(prefix+"summary.csv"))
        check(len(raw) == 3500 and len(summary) == 25, base)
        check({(int(r["threads"]), int(r["heavy_percent"])) for r in summary} ==
              {(t, p) for t in (1, 2, 4, 6, 12) for p in (0, 10, 25, 50, 90)}, "long-row grid")
        check(all(0 < float(r[k]) < math.inf for r in raw for k in ("whole_ms", "split_ms")),
              "long-row timing")
        for s in summary:
            group = [r for r in raw if all(r[k] == s[k] for k in ("threads", "heavy_percent"))]
            ratios = []
            for i in range(1, 8):
                trial = [r for r in group if int(r["round"]) == i]
                check(sorted(int(r["trial"]) for r in trial) == list(range(1, 21)), "long-row grid")
                check(all(int(r["batch"]) == 3 for r in trial), "long-row batch")
                times = [median(float(r[k]) for r in trial) for k in ("whole_ms", "split_ms")]
                ratios.append(times[0]/times[1])
            check(median(ratios) == float(s["median_speedup"]) and
                  min(ratios) == float(s["min_speedup"]) and max(ratios) == float(s["max_speedup"]) and
                  int(s["wins"]) == sum(r > 1 for r in ratios), "long-row summary")
    print("PASS  3 sets of 3,500 paired timings and 75 summaries")


def verify_locality():
    raw = table(DATA/"locality"/"raw.csv")
    summary = table(DATA/"locality"/"summary.csv")
    check(len(raw) == 1920 and len(summary) == 12, "locality counts")
    check({(int(r["rows"]), int(r["threads"]), r["method"]) for r in summary} ==
          {(n, t, m) for n in (4096, 32768, 240000) for t in (1, 6) for m in ("rows", "avx2")},
          "locality grid")
    check(all(0 < float(r["ms"]) < math.inf and int(r["batch"]) == 3 for r in raw), "locality time")
    for s in summary:
        group = [r for r in raw if all(r[k] == s[k] for k in ("rows", "threads", "method"))]
        ratios, footprints = [], []
        for seed in (11, 23, 47, 61, 89):
            times, blocks = [], []
            for layout in ("local", "permuted"):
                rows = [r for r in group if int(r["seed"]) == seed and r["layout"] == layout]
                check(sorted(int(r["trial"]) for r in rows) == list(range(1, 17)), "locality trials")
                check(sorted(int(r["slot"]) for r in rows) == sorted(list(range(1, 5))*4), "order")
                check(len({r["blocks"] for r in rows}) == 1, "footprint mismatch")
                times.append(median(float(r["ms"]) for r in rows))
                blocks.append(int(rows[0]["blocks"]))
            ratios.append(times[1]/times[0])
            footprints.append(blocks[1]/blocks[0])
        check(float(s["median_permuted_vs_local"]) == median(ratios) and
              math.isclose(float(s["footprint_ratio"]), median(footprints), rel_tol=1e-12) and
              float(s["min_ratio"]) == min(ratios) and float(s["max_ratio"]) == max(ratios) and
              int(s["local_wins"]) == sum(r > 1 for r in ratios), "locality ratios")
    print("PASS  1,920 locality measurements and 12 paired summaries")


def verify_matrices():
    for name, n in (("mac_econ_fwd500", 206500), ("email-EuAll", 265214)):
        d = DATA/name
        oracle = json.loads((d/"oracle.json").read_text(encoding="utf-8"))
        check(oracle["rows"] == n and digest(d/"product.csv") == oracle["checked_sha"], "product digest")
        with (d/"product.csv").open(encoding="ascii", newline="") as f:
            count = 0
            for count, row in enumerate(csv.DictReader(f), 1):
                check(count == int(row["row"]) and math.isfinite(float(row["y"])), "product")
            check(count == n, "row count")
        raw, summary = table(d/"raw.csv"), table(d/"summary.csv")
        check(len(raw) == 360 and len(summary) == 30, "custom grid")
        check({(int(r["threads"]), r["method"]) for r in summary} ==
              {(t, m) for t in (1, 2, 4, 6, 12)
               for m in ("rows", "nnz", "avx2", "nnz_avx2", "adaptive", "split")}, "user grid")
        check(all(0 < float(r["ms"]) < math.inf and int(r["batch"]) == 3 for r in raw), "user timings")
        for s in summary:
            group = [r for r in raw if r["threads"] == s["threads"]]
            matched = [r for r in group if r["method"] == s["method"]]
            check(sorted(int(r["trial"]) for r in matched) == list(range(1, 13)), "custom trials")
            base = median(float(r["ms"]) for r in group if r["method"] == "rows")
            ms = median(float(r["ms"]) for r in matched)
            check(ms == float(s["median_ms"]) and base/ms == float(s["vs_rows"]), "custom summary")
    print("PASS  471,714 saved outputs and 720 custom measurements")



if __name__ == "__main__":
    verify_prs()
    verify_long()
    verify_locality()
    verify_matrices()
