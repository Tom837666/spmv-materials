"""Draw the two controlled sweeps from verified medians, with a shared scale."""
import argparse
from collections import defaultdict

import aggregate_runs as tables
from boundary_inputs import DATA
from chart import Chart, MAIN, MUTED
from verify_submission import require


def draw(records):
    c = Chart(1136, 528, "SpMV | routing thresholds",
              "Left: AVX2 versus scalar. Right: balanced partitions versus equal rows. Both exclude setup.")
    c.label(35, 38, "SpMV   /   CONTROLLED INPUTS     •     3 COLUMN STRIDES     •     12 MATCHED TRIALS", 15, MAIN, 650)
    c.label(35, 80, "Do the existing thresholds mark a performance transition?", 31, weight=700)
    c.label(35, 114, "Equal-row scalar time divided by method time, excluding setup. Orange lines mark the current thresholds.", 17, MUTED)
    data = defaultdict(list)
    for r in records:
        data[r["axis"], int(r["threads"])].append((int(r["level"]), float(r["rows_over_alternative"])))

    def stroke(x1, y1, x2, y2, color, thick=1, dash="none"):
        c.svg.append(f'<line x1="{x1:.2f}" y1="{y1:.2f}" x2="{x2:.2f}" y2="{y2:.2f}" '
                     f'stroke="{color}" stroke-width="{thick}" stroke-dasharray="{dash}"/>')

    def dot(x, y, col):
        c.svg.append(f'<circle cx="{x:.2f}" cy="{y:.2f}" r="4.1" fill="{col}" stroke="white" stroke-width="1.2"/>')

    def height(v):
        return 194 + (1.5 - v) * 345

    for x0, axis, a, b, ticks, limit, title, caption in (
        (94, "degree", 12, 24, [12, 14, 16, 18, 20, 22, 24], 16,
         "Speedup from AVX2 gather", "Nonzeros per row"),
        (652, "imbalance", 0, 50, [0, 5, 10, 15, 20, 25, 30, 40, 50], 15,
         "Speedup from repartitioning", "Largest partition load / mean load"),
    ):
        def xpos(v):
            return x0 + 430 * (v - a) / (b - a)
        c.label(x0 - 57, 159, title, 20, weight=700)
        for y in (1, 1.1, 1.2, 1.3, 1.4, 1.5):
            stroke(x0, height(y), x0 + 430, height(y), "#c7d5dd" if y != 1 else "#688795")
            c.label(x0 - 13, height(y) + 5, f"{y:.1f}×", 15, MUTED, align="end")
        for x in ticks:
            t = str(x) if axis == "degree" else f"{1 + x / 100:.2f}"
            c.label(round(xpos(x), 2), 403, t, 14, "#99400d" if x == limit else MUTED,
                    700 if x == limit else 400, "middle")
        stroke(xpos(limit), 183, xpos(limit), 380, "#c2672f", 2, "5 4")
        c.label(x0 + 215, 433, caption, 17, MUTED, 600, "middle")
        for threads, color in ((1, "#405da4"), (6, MAIN)):
            if axis == "imbalance" and threads == 1:
                continue
            group = sorted(data[axis, threads])
            require(len(group) == (13 if axis == "degree" else 10), "series length")
            xy = [(xpos(x), height(y)) for x, y in group]
            require(all(180 <= y <= 380 for x, y in xy), "point outside chart")
            for (x, y), (u, v) in zip(xy[:-1], xy[1:]):
                stroke(x, y, u, v, color, 2.5)
            for x, y in xy:
                dot(x, y, color)
    for x, color, label in ((39, "#405da4", "1 thread"), (181, MAIN, "6 threads")):
        stroke(x, 470, x + 23, 470, color, 2.5)
        dot(x + 11, 470, color)
        c.label(x + 33, 476, label, 16, MUTED)
    c.label(39, 508, "Points show medians across three strides. Lines connect measured levels. Individual strides can fall below 1.", 16, MUTED)
    return c.render()


def verify(write=False):
    plot = draw(tables.load(DATA / "summary.csv"))
    file = DATA / "thresholds.svg"
    if write:
        file.write_bytes(plot)
    require(file.read_bytes().replace(b"\r\n", b"\n") == plot, "threshold plot")
    print("PASS  36 plotted medians at the two planning thresholds")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--write", action="store_true")
    verify(cli.parse_args().write)
