"""Rebuild the quantitative tables in the course report using the nine full runs."""
from statistics import median
from pathlib import Path
import math
import aggregate_runs as pool
from panel_count import count

root = Path(__file__).resolve().parents[1]
folders = pool.archive + [pool.ext/"full", pool.data/"release"]
out = root/"results"/"report-metrics.csv"


def render_metrics():
    runs = pool.load_all(folders)
    peaks = [{int(r["threads"]): r for r in pool.load(d/"peaks.csv")} for d in folders]
    plans = {(p["matrix"], int(p["threads"])):p for p in pool.load(folders[-1]/"plan.csv")}
    keys = [key[:2] for key in sorted(runs[0]) if key[2] == "adaptive"]
    rows = []
    for m, t in keys:
        plan = plans[m, t]
        loads = count(t)[5] if m == "stencil27" else int(plan["nnz"])
        all_bw = [float(peak[t]["triad_GBs"]) for peak in peaks]
        skip = all_bw.index(min(all_bw))
        for i, r in enumerate(runs):
            base, opt = r[m,t,"rows"], r[m,t,"adaptive"]
            def val(name, method="adaptive"):
                return float(r[m,t,method][name])
            ms = val("median_ms")
            delay = val("median_ms", "rows") - ms
            setup = (val("plan_us") - val("plan_us", "rows")) / 1000
            gain = max(1, math.floor(setup / delay) + 1) if delay > 0 else ""
            nz, n = int(opt["nnz"]), int(opt["rows"])
            full = 12*nz + 4*(n+1) + 8*(int(opt["cols"])+n)
            reuse = full-12*(nz-loads)
            peak = float(peaks[i][t]["fma_GFLOPs"])
            rows.append(dict(matrix=m,threads=t,run=pool.names[i],
                rows_ms=base["median_ms"],adaptive_ms=ms,adaptive_GFLOPs=val("GFLOPs"),
                rows_GFLOPs=val("GFLOPs","rows"),effective_GBs=val("effective_GBs"),
                nnz_vs_rows=val("vs_rows","nnz"),avx2_vs_rows=val("vs_rows","avx2"),
                nnz_avx2_vs_rows=val("vs_rows","nnz_avx2"),adaptive_vs_rows=val("vs_rows"),
                adaptive_vs_hpcg=val("median_ms","hpcg") / ms if m=="stencil27" else "",
                scaling=val("same_method_scaling"),extra_setup_ms=setup,first_faster_call=gain,
                rows_first_ms=val("median_ms","rows")+val("plan_us","rows")/1000,
                adaptive_first_ms=ms+val("plan_us")/1000,
                triad_GBs=all_bw[i],fma_GFLOPs=peak,lowest_triad=int(i==skip),
                logical_B=full,logical_intensity=2*nz/full,
                logical_roof_GFLOPs=min(peak,all_bw[i]*2*nz/full),
                source_pairs=loads,reuse_estimated_B=reuse,reuse_estimated_I=2*nz/reuse,
                reuse_estimated_roof_GFLOPs=min(peak,all_bw[i]*2*nz/reuse)))
    return rows


def check_metrics(write=False):
    values = render_metrics()
    content = pool.render(values)
    if write:
        out.write_bytes(content)
    if out.read_bytes().replace(b"\r\n", b"\n") != content or len(values)!=540:
        raise ValueError("report-metrics.csv is inconsistent")
    print("PASS  540 run, matrix and thread combinations")
    for m in ("stencil27", "email-EuAll", "mac_econ_fwd500", "clustered_4"):
        subset = [v for v in values if v["matrix"]==m and v["threads"]==6]
        all_m = median(v["adaptive_vs_rows"] for v in subset)
        sensitivity = median(v["adaptive_vs_rows"] for v in subset if not v["lowest_triad"])
        print(f"{m:<17} 6 threads   all nine {all_m:.3f}x   omit lowest triad {sensitivity:.3f}x")


if __name__ == "__main__":
    import sys
    check_metrics("--write" in sys.argv)
