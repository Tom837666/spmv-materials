"""Create two printable A4 speaking cards from the timed sections of DEFENSE.md."""
from pathlib import Path
import os
import re
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4
from reportlab.pdfbase import pdfmetrics as fm
from reportlab.pdfbase.ttfonts import TTFont

ROOT = Path(__file__).resolve().parents[1]
W, H = A4
L, R = 39, W-39
INK, TEAL, SUB = "#102f41", "#00786d", "#314e60"
LINE, MINT = "#d1dfe0", "#e9f5f2"
OUTPUT = ROOT/"答辩手卡.pdf"


def parse(text):
    records = []
    for block in text.split("\n### ")[1:]:
        head, body = block.strip().split("\n\n")[:2]
        records.append((head.split(" · "), body.strip()))
    if [h[0] for h, s in records] != [f"{i:02d}" for i in range(1, 9)]*2:
        raise ValueError("Expected eight slide sections and eight questions")
    return records[:8], records[8:]


def lines(text, width, size):
    tokens = re.findall(r"[0-9]+(?:[,.][0-9]+)*(?:%|×)?|[A-Za-z]+(?:[0-9]+)?|.", text)
    rows, row = [], ""
    for tok in tokens:
        if fm.stringWidth(row+tok, "cn", size) > width-12 and row and tok not in "，。、？）！":
            rows.append(row.rstrip())
            row = tok.lstrip()
        else:
            row += tok
    if row:
        rows.append(row.rstrip())
    return rows


class Cards:
    def __init__(self):
        self.c = Canvas(str(OUTPUT), pagesize=A4, invariant=1, pageCompression=1)
        self.c.setTitle("SpMV 五分钟答辩讲稿与八个追问")
        self.c.setAuthor("SpMV 课程项目 · Codex")

    def text(self, x, y, s, size=10.4, color=SUB, face="cn", right=False):
        width = fm.stringWidth(s, face, size)
        if (x-width if right else x) < L-1 or (x if right else x+width) > R+1:
            raise ValueError(f"Line too wide: {s}")
        self.c.setFont(face, size)
        self.c.setFillColor(HexColor(color))
        op = self.c.drawRightString if right else self.c.drawString
        op(x, H-y, s)

    def line(self, y, color=LINE, weight=.65):
        self.c.setStrokeColor(HexColor(color))
        self.c.setLineWidth(weight)
        self.c.line(L, H-y, R, H-y)

    def card(self, number, records, title, subtitle, tip):
        first = number == 1
        marker = "page-"+str(number)
        self.c.bookmarkPage(marker)
        self.c.addOutlineEntry(title, marker, 0)
        self.text(L, 31, "SpMV    /    计算机组成与体系结构", 9.5, TEAL, "bd")
        self.text(R, 31, "讲稿    01 / 02" if first else "问答    02 / 02", 9.5, SUB, right=True)
        self.line(42, TEAL, 1.3)
        self.text(L, 77, title, 23, INK, "bd")
        self.text(L, 99, subtitle, 10.1)
        x = L + (87 if first else 39)
        layout = None
        for size in (10.6, 10.4, 10.2, 10.0, 9.8):
            body = [lines(b, R-x, size) for h, b in records]
            line_h = size*1.43
            space = (751-119-len(records)*19-sum(len(row) for row in body)*line_h)/len(records)
            if space >= 9:
                layout = size, line_h, body, space
                break
        if layout is None:
            raise ValueError("Text is too long. Shorten the script before rendering.")
        size, line_h, body, space = layout
        y = 119
        print(number, size, [len(b) for b in body], "extra spacing", round(space, 1))
        for (head, s), rows in zip(records, body):
            self.line(y)
            top = y + 15 + (space-9)*.35
            self.text(L, top, ("第 "+head[0]+" 页") if first else head[0], 10.1, TEAL, "bd")
            if first:
                self.text(L, top+17, head[1], 9.1, SUB)
            self.text(x, top, head[-1], 11.5, INK, "bd")
            for j, row in enumerate(rows):
                self.text(x, top+16+j*line_h, row, size)
            y += 19+line_h*len(rows)+space
        self.c.setFillColor(HexColor(MINT))
        self.c.rect(L, H-788, R-L, 33, stroke=0, fill=1)
        self.text(L+10, 776, tip, 10, TEAL, "bd")
        self.text(L, 808, "六线程主测  /  2026.12.16" if first else "数据与来源  /  results、LOG.md、upstream", 8.7, SUB)
        self.text(R, 808, "演示用 index.html" if first else "打开 HPCG 公开 PR #87", 8.7, TEAL, "bd", True)
        if not first:
            self.c.linkURL("https://github.com/hpcg-benchmark/hpcg/pull/87",
                           (R-115, H-814, R, H-795), relative=0, thickness=0)
        self.c.showPage()


def main():
    for face, filename in [("cn", "msyh.ttc"), ("bd", "msyhbd.ttc")]:
        font = os.environ.get("FONT_"+face.upper(), "C:/Windows/Fonts/"+filename)
        fm.registerFont(TTFont(face, font, subfontIndex=0))
    speech, faq = parse((ROOT/"DEFENSE.md").read_text(encoding="utf8"))
    deck = Cards()
    deck.card(1, speech, "多核 SpMV 优化的五分钟讲稿",
              "与八页幻灯片顺序一致。讲主测时固定六线程，分别说清基线、耗时和建表成本。",
              "现场演示    切换 3 次与 4 次调用，预计总耗时从多用 2.15 ms 变为节省 4.56 ms。")
    deck.card(2, faq, "答辩追问与核对要点",
              "先说明比较口径，再展示证据。主测、复测和五轮补测分开引用。",
              "代码定位    kernels.hpp 里的 plan 决定分区，translates 验证相邻行，panel 跨行累加。")
    deck.c.save()


if __name__ == "__main__":
    main()
