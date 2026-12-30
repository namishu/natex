"""Measure gaps between known-size boxes, independently of glyph outlines."""
from pathlib import Path

import pymupdf as pdf

from support.compile import compile_case


def check_body_spacing(work, env):
    """Check natural text and tall math without inserting measurement rules."""
    compile_case(Path(__file__).with_name("cases") / "body-spacing.tex", work, env)
    with pdf.open(work / "body-spacing.pdf") as doc:
        assert len(doc) == 5
        for page in doc:
            grid = page.rect.width / 32
            y = {s["text"].strip(): s["origin"][1] / grid
                 for b in page.get_text("dict", flags=pdf.TEXTFLAGS_TEXT)["blocks"]
                 for line in b["lines"] for s in line["spans"]}
            images = [pdf.Rect(i["bbox"]) for i in page.get_image_info()]
            if page.number == 4:
                cells = [d["scissor"] for d in page.get_drawings(extended=True)
                         if d["type"] == "clip" and d["scissor"].width < 10 * grid]
                assert len(cells) == 4
                for cell in cells:
                    assert abs((cell.y0 - images[0].y1) / grid - 1) < .005
                    assert abs(y["Finish"] - cell.y1 / grid - 1.75) < .005
                continue
            image, = images
            assert abs(y["先求和，再取平均值。"] - 4.75) < .005
            assert abs(y["Beta"] - y["Alpha"] - 1.5) < .005
            assert abs(y["Finish"] - image.y1 / grid - 1.75) < .005
            positions = (y["Alpha"], image.y0 / grid, y["Finish"])
            if page.number == 0:
                assert abs(y["Alpha"] - 8.75) < .005
                single = positions
            elif page.number == 1:
                aligned = positions
                delta = aligned[0] - single[0]
                assert delta > 1
                assert all(abs(a - b - delta) < .005 for a, b in zip(aligned, single))
            else:
                assert all(abs(a - b) < .005 for a, b in zip(positions, aligned))


def check_spacing_rules(work, env):
    """Each probe occupies one grid row. Only the empty space between rows counts."""
    # One example per rule. The natural-content fixture covers taller blocks
    # and the same layout in different containers.
    cases = {
        "lines and paragraphs": (
            r"\probe North\\\probe East\par \probe South", (0, 1)),
        "unordered list": (
            r"\probe Start\begin{itemize}\item \probe East\item \probe West\end{itemize}\probe End",
            (1, .5, 1)),
        "ordered list": (
            r"\probe Start\begin{enumerate}\item \probe Red\item \probe Blue\end{enumerate}\probe End",
            (1, .5, 1)),
        "blocks and proof": (
            r"\begin{block}{}\probe Wind\end{block}"
            r"\begin{alertblock}{}\probe Snow\end{alertblock}"
            r"\begin{exampleblock}{}\probe Rain\end{exampleblock}"
            r"\begin{proof}\probe Done\end{proof}\probe End",
            (1, 1, 1, 1)),
        "short and long math introductions": (
            r"\probe Sum \[ \probe 2+3=5 \]"
            r"\probe A longer line reaching beyond the center of this page \[ \probe 2+3=5 \]"
            r"\probe End", (1, 1, 1, 1)),
        "consecutive displays and table": (
            r"\[ \probe x=2 \]\par \[ \probe y=3 \]"
            r"\begin{table}\begin{tabular}{ll}\probe A & 1\\\probe B & 2\end{tabular}\end{table}"
            r"\probe End", (1, 1, 0, 1)),
        "adjacent floats and return to text": (
            r"\probe Start\begin{table}\begin{tabular*}{40mm}{l@{\extracolsep{\fill}}r}"
            r"\probe X & 4\end{tabular*}\end{table}"
            r"\begin{figure}\includegraphics[height=\natexgrid]{wide.png}\end{figure}\probe End",
            (1, 1, 1)),
    }
    source = work / "spacing-rules.tex"
    source.write_text("\n".join([
        r"\documentclass[check=strict]{nbeamer}",
        r"\newcommand{\probe}{\rule[-.25\natexgrid]{.2\natexgrid}{\natexgrid}}",
        r"\begin{document}",
        *(rf"\begin{{frame}}{{{name}}}{body}\end{{frame}}" for name, (body, _) in cases.items()),
        r"\end{document}"]))
    compile_case(source, work, env)
    with pdf.open(source.with_suffix(".pdf")) as doc:
        for page, (name, (_, expected)) in zip(doc, cases.items(), strict=True):
            grid = page.rect.width / 32
            boxes = [d["rect"] for d in page.get_drawings()
                     if abs((d["width"] or 0) - .2 * grid) < .05]
            boxes.extend(pdf.Rect(i["bbox"]) for i in page.get_image_info())
            boxes.sort(key=lambda b: b.y0)
            assert len(boxes) == len(expected) + 1, (name, boxes)
            assert abs(boxes[0].y0 / grid - 4) < .005, (name, boxes[0])
            for i, target in enumerate(expected):
                gap = (boxes[i + 1].y0 - boxes[i].y1) / grid
                assert abs(gap - target) < .005, (name, i, gap, target)
