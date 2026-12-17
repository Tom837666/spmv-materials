"""Small deterministic SVG helpers for the two GitHub tables. No font downloads or JS."""
from html import escape

INK, MUTED, MAIN, FAINT = "#172f45", "#445e72", "#00675f", "#edf2f5"


def tint(value):
    """Use the same descriptive breakpoints for both tables, not significance tests."""
    if value < .95:
        return "#ffdfbe", "#834015"
    if value < 1.05:
        return FAINT, INK
    if value < 1.15:
        return "#d7efe9", "#075e55"
    if value < 1.50:
        return "#9fdbca", "#094e48"
    return MAIN, "white"


class Chart:
    def __init__(self, width, height, title, description):
        self.width = width
        self.height = height
        self.svg = [
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
            f'viewBox="0 0 {width} {height}" role="img" aria-labelledby="title desc">',
            f'<title id="title">{escape(title)}</title><desc id="desc">{escape(description)}</desc>',
            '<rect width="100%" height="100%" fill="white"/>',
            '<g font-family="Segoe UI,Arial,sans-serif" fill="#172f45">',
        ]

    def label(self, x, y, text, size=17, color=INK, weight=400, align="start"):
        self.svg.append(f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{weight}" '
                        f'fill="{color}" text-anchor="{align}">{escape(str(text))}</text>')

    def bar(self, x, y, width, height, fill, radius=0):
        self.svg.append(f'<rect x="{x}" y="{y}" width="{width}" height="{height}" '
                        f'rx="{radius}" fill="{fill}"/>')

    def cell(self, x, y, w, value):
        bg, fg = tint(value)
        self.bar(x + 2, y, w - 4, 36, bg, 4)
        self.label(x + w / 2, y + 24, f"{value:.3f}×", 17, fg, 600, "middle")

    def legend(self, x, y):
        for sample, label, dx in ((.9, "< 0.95", 132), (1, "0.95 to < 1.05", 196),
                                  (1.1, "1.05 to < 1.15", 196), (1.25, "1.15 to < 1.50", 196),
                                  (2, "≥ 1.50", 130)):
            self.bar(x, y - 14, 18, 18, tint(sample)[0], 3)
            self.label(x + 28, y, label, 16, MUTED)
            x += dx

    def render(self):
        return ("\n".join(self.svg + ["</g>", "</svg>"]) + "\n").encode("utf-8")
