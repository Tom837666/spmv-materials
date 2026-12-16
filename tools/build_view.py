"""Rebuild the self-contained offline viewer from verified experiment data."""
from pathlib import Path
import argparse
import json

from verify_submission import ROOT, DIMS, T, METHODS, FOLDERS, check_archive


def build_html():
    plans, meta, summaries, peaks, _ = check_archive()
    # Keep full precision. The browser rounds only the final displayed numbers.
    fields = ("median_ms", "q1_ms", "q3_ms", "plan_us", "vs_rows", "same_method_scaling",
              "GFLOPs", "effective_GBs", "AI", "max_abs_error")
    names = ["主测", "复测"] + [f"补测 {n:02d}" for n in range(1, 6)]
    result = {"threads": T, "inputs": DIMS, "cases": {}, "runs": []}
    for i, folder in enumerate(FOLDERS):
        result["runs"].append(dict(name=names[i], root=folder.relative_to(ROOT).as_posix(),
                                   stamp=meta[i]["started"][11:19],
                                   peak={t: [float(peaks[i][t][field]) for field in
                                             ("triad_GBs", "fma_GFLOPs")] for t in T}))
    for m in DIMS:
        cases = {}
        for t in T:
            p = plans[m, t]
            plan = {k: list(map(int, p[k].split("|"))) for k in ("equal_row_nnz", "adaptive_nnz")}
            for f in ("panel16_rows", "panel4_rows", "gather_rows", "scalar_only_rows",
                      "shared_nnz", "repartitioned"):
                plan[f] = int(p[f])
            block = []
            for run in summaries:
                variants = {}
                for v in METHODS + ("hpcg",):
                    if (m, t, v) in run:
                        row = run[m, t, v]
                        variants[v] = {c: float(row[c]) for c in fields}
                block.append(variants)
            cases[t] = dict(plan=plan, data=block)
        result["cases"][m] = cases
    text = json.dumps(result, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
    text = text.replace("<", "\\u003c")
    source = Path(__file__).with_name("view_template.html").read_text(encoding="utf8")
    marker = "%%ARCHIVE%%"
    if source.count(marker) != 1:
        raise RuntimeError("Viewer template must contain exactly one archive marker")
    return source.replace(marker, text).encode("utf8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="read-only consistency check")
    opts = parser.parse_args()
    target = ROOT/"index.html"
    html = build_html()
    if opts.check:
        if target.read_bytes() != html:
            raise SystemExit("Viewer out of date. Run python tools/build_view.py")
    else:
        target.write_bytes(html)
    print(f"PASS index.html ({len(html)} bytes, 420 experiment views)")
