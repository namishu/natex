from pathlib import Path

import pymupdf as pdf

from support.compile import compile_case

CASES = Path(__file__).with_name("cases")


def check_article_spacing(work, env):
    compile_case(CASES / "spacing.tex", work, env, passes=2)
    mm = 72 / 25.4
    with pdf.open(work / "spacing.pdf") as doc:
        page = doc[0]
        # Measure baselines, since code and body fonts have different ascenders.
        spans = [s for b in page.get_text("dict")["blocks"] for line in b["lines"] for s in line["spans"]]
        # First matches for Alpha and Beta are the entries in the contents.
        for upper, lower, gap in (("Alpha", "Beta", 7.5), ("Before", "CodeOne", 9),
                                  ("CodeOne", "CodeTwo", 6), ("CodeTwo", "After", 9),
                                  ("CaptionStart", "CaptionEnd", 4.5)):
            y1, y2 = (next(s["origin"][1] for s in spans if word in s["text"]) for word in (upper, lower))
            assert abs(y2 - y1 - gap * mm) < .15, (upper, lower, y1, y2)
        # The guide frames must move and resize with the actual text area.
        edges = [d["rect"] for d in page.get_drawings() if d["rect"].height < .5]
        for y in (12, 24, 30, 264, 270, 282):
            assert any(abs(r.y0 / mm - y) < .2 and abs(r.x0 / mm - 18) < .2
                       and abs(r.x1 / mm - 174) < .2 for r in edges), (y, edges)


def check_article(work, env):
    compile_case(CASES / "article.tex", work, env)
    with pdf.open(work / "article.pdf") as doc:
        assert len(doc) == 2
        mm = 72 / 25.4
        assert abs(doc[0].rect.width - 210 * mm) < .1
        assert abs(doc[0].rect.height - 297 * mm) < .1
        first, = doc[0].search_for("Alpha")
        second, = doc[0].search_for("Beta")
        assert abs(first.x0 - 24 * mm) < .1
        assert abs(second.y0 - first.y0 - 6 * mm) < .1
        third, = doc[0].search_for("Delta")
        assert abs(third.x0 - first.x0) < .1
        assert abs(third.y0 - second.y0 - 9 * mm) < .1
        lines = [d["rect"] for d in doc[0].get_drawings()]
        assert len(lines) >= 86 and not doc[1].get_drawings()
        edges = [r.y0 / mm for r in lines if r.height < .5 and abs(r.width - 162 * mm) < 1]
        for row in (1, 3, 4, 45, 46, 48):
            assert any(abs(y - (1.5 + row * 6)) < .2 for y in edges), edges
        # Measure the printed digits, ignoring the light grid and footer border.
        for page in doc:
            clip = pdf.Rect(100 * mm, 279 * mm, 110 * mm, 288 * mm)
            pix = page.get_pixmap(matrix=pdf.Matrix(8, 8), colorspace=pdf.csGRAY, clip=clip)
            rows = [i // pix.stride for i, value in enumerate(pix.samples) if value < 100]
            assert rows
            center = (pix.y + (rows[0] + rows[-1] + 1) / 2) / (8 * mm)
            assert abs(center - 283.5) < .1, center
        colors = {s["text"].strip(): s["color"] for b in doc[1].get_text("dict")["blocks"]
                  for line in b["lines"] for s in line["spans"]}
        assert colors["Warning"] == 0xB55F5F
        assert colors["Emphasis"] == 0x154F91 and colors["Muted"] == 0x686868
