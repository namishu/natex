from pathlib import Path

import pymupdf as pdf

from support.compile import compile_case

CASES = Path(__file__).with_name("cases")


def check_wrappers(work, env):
    source = work / "wrappers.tex"

    def compile_frames(option, body, expected=0):
        source.write_text("\n".join([
            rf"\documentclass{option}{{nbeamer}}", r"\usepackage{nbeamer-images}",
            r"\begin{document}", r"\begin{frame}", body,
            r"\end{frame}", r"\end{document}",
        ]))
        compile_case(source, work, env, expected=expected)
        return source.with_suffix(".log").read_text()

    cases = {
        "tabular outside table": r"\begin{tabular}{c}A\end{tabular}",
        "tabular* outside table": r"\begin{tabular*}{20mm}{c}B\end{tabular*}",
        r"\includegraphics outside figure": r"\includegraphics[width=10mm]{wide.png}",
    }
    table, star, image = cases.values()
    wrapped = (rf"\begin{{table}}{table}{star}\end{{table}}"
               rf"\begin{{figure}}\mbox{{{image}}}\end{{figure}}")
    body = wrapped + "\n".join(cases.values())
    for option in ("", "[check=warn]", "[check=off]"):
        log = compile_frames(option, body)
        for message in cases:
            assert log.count("Class nbeamer Warning: " + message) == (option != "[check=off]")
    for message, content in cases.items():
        log = compile_frames("[check=strict]", content, expected=1)
        assert "Class nbeamer Error: " + message in log
    compile_frames("[check=strict]", wrapped + r"""
        \begin{tikzpicture}\draw (0,0) -- (1,0);\end{tikzpicture}
        \end{frame}
        \begin{frame}
        \begin{nimagegrid}[rows=1,columns=2]\nimage{wide.png}\nimage{wide.png}\end{nimagegrid}
        \end{frame}
        \begin{frame}
        \begin{figure}\includegraphics<2>[width=10mm]{wide.png}\end{figure}""")


def check_layout(work, env, *, code=False):
    """Compare first and subsequent elements across top-aligned containers."""
    table = r"\toprule Marker\\\bottomrule"
    elements = {
        "text": "Marker",
        "verbatim": "\\begin{verbatim}\nMarker\n\\end{verbatim}",
        "itemize": r"\begin{itemize}\item Marker\end{itemize}",
        "enumerate": r"\begin{enumerate}\item Marker\end{enumerate}",
        "block": r"\begin{block}{Marker}Body\end{block}",
        "figure": r"\begin{figure}\includegraphics[width=20mm]{wide.png}\end{figure}",
        "tabular": rf"\begin{{table}}\begin{{tabular}}{{l}}{table}\end{{tabular}}\end{{table}}",
        "tabular*": rf"\begin{{table}}\begin{{tabular*}}{{40mm}}{{l}}{table}\end{{tabular*}}\end{{table}}",
    }
    packages = []
    if code:
        elements = {
            "ncode": "\\begin{ncode}\nMarker\n\\end{ncode}",
        }
        packages.append(r"\usepackage{nbeamer-code}")
    containers = [
        ("", ""),
        (r"\begin{columns}\begin{column}{\linewidth}", r"\end{column}\end{columns}"),
        (r"\begin{minipage}[t]{\linewidth}", r"\end{minipage}"),
    ]
    frames = []
    cases = []
    for kind, content in elements.items():
        for intro in ("", r"Intro\par"):
            for start, end in containers:
                frames.append("\n".join([r"\begin{frame}[fragile]{Layout}", start, intro,
                                         content, end, r"\end{frame}"]))
                cases.append((kind, intro))

    source = work / ("code-layout.tex" if code else "layout.tex")
    source.write_text("\n".join([r"\documentclass{nbeamer}",
                                 *packages, r"\begin{document}",
                                 *frames, r"\end{document}"]))
    compile_case(source, work, env)
    with pdf.open(source.with_suffix(".pdf")) as doc:
        positions = {}
        for page, case in zip(doc, cases, strict=True):
            kind, intro = case
            grid = page.rect.width / 32
            if kind == "figure":
                image, = page.get_image_info()
                y = image["bbox"][1]
            elif kind.startswith("tabular"):
                y = min(path["rect"].y0 - path["width"] / 2 for path in page.get_drawings()
                        if path["rect"].height < .01 and path["rect"].width > grid)
            else:
                y = next(span["origin"][1] for block in page.get_text("dict")["blocks"]
                         for line in block.get("lines", []) for span in line["spans"]
                         if "Marker" in span["text"])
            offset = y - 4 * grid
            if not intro:
                target = 0 if kind in ("figure", "tabular", "tabular*") else .75 * grid
                assert abs(offset - target) < .05, (case, offset, target)
            elif kind in ("text", "ncode", "itemize", "enumerate", "block"):
                assert abs(offset - 2.75 * grid) < .05, (case, offset)
            else:
                assert offset > 1.5 * grid, (case, offset)
            if case in positions:
                assert abs(offset - positions[case]) < .05, (case, offset, positions[case])
            else:
                positions[case] = offset


def check_rhythm(work, env):
    compile_case(CASES / "rhythm.tex", work, env)
    with pdf.open(work / "rhythm.pdf") as doc:
        for page, columns in zip(doc, (1, 2, 1, 2, 1), strict=True):
            grid = page.rect.width / 32
            spans = [span for block in page.get_text("dict")["blocks"]
                     for line in block.get("lines", []) for span in line["spans"]]
            rows = [sorted(span["origin"] for span in spans if span["text"] == word)
                    for word in ("Item", "Alpha", "Beta", "Gamma")]
            assert all(len(row) == columns for row in rows)
            for (_, item), (_, first), (_, wrapped), (_, paragraph) in zip(*rows):
                assert abs(item - 4.75 * grid) < .05, page.number
                assert abs(first - item - 2 * grid) < .05, page.number
                assert abs(wrapped - first - grid) < .05, page.number
                assert abs(paragraph - wrapped - 2 * grid) < .05, page.number


def check_boundaries(work, env):
    compile_case(CASES / "boundaries.tex", work, env)
    with pdf.open(work / "boundaries.pdf") as doc:
        assert len(doc) == 16
        for page in doc:
            grid = page.rect.width / 32
            y = {span["text"].strip(): span["origin"][1] for block in page.get_text("dict")["blocks"]
                 for line in block.get("lines", []) for span in line["spans"]}
            if 4 <= page.number < 10:  # Named block, alertblock and exampleblock, each in two positions.
                title, = page.search_for("Title.")
                first, = page.search_for("First")
                continued, = page.search_for("Continued")
                assert abs(first.x0 - title.x1 - grid) < .05, (page.number, title, first)
                assert abs(continued.x0 - title.x0) < .05
                assert abs(y["Title."] - y["First"]) < .05, (page.number, y)
            pairs = [("Inside", "Outside")]
            if 4 <= page.number < 14:  # Blocks and proofs contain an explicit first paragraph.
                pairs.append(("Continued" if page.number < 10 else "First", "Inside"))
            if page.number >= 14:  # Nested lists must retain both items.
                pairs.extend([("Outer", "Inner"), ("Inner", "Inside")])
            for above, below in pairs:
                gap = (y[below] - y[above]) / grid
                assert abs(gap - 2) < .005, (page.number + 1, above, below, gap)


def check_container_exits(work, env):
    compile_case(CASES / "container-exits.tex", work, env)
    with pdf.open(work / "container-exits.pdf") as doc:
        for page, expected in zip(doc, [2]*9 + [3] + [2]*5, strict=True):
            grid = page.rect.width / 32
            spans = [span for block in page.get_text("dict")["blocks"]
                     for line in block["lines"] for span in line["spans"]]
            def baseline(word):
                return next(s["origin"][1] for s in spans if word in s["text"])
            gap = (baseline("Next") - baseline("Last")) / grid
            assert abs(gap - expected) < .005, (page.number + 1, gap)


def check_container_heights(work, env):
    compile_case(CASES / "container-heights.tex", work, env)
    with pdf.open(work / "container-heights.pdf") as doc:
        assert len(doc) == 11
        rows = []
        for page in doc:
            grid = page.rect.width / 32
            rows.append({span["text"].strip(): span["origin"][1] / grid
                         for block in page.get_text("dict")["blocks"]
                         for line in block["lines"] for span in line["spans"]})
        # A changed fixed height, or a taller picture, moves the following
        # paragraph by precisely that amount, including fractional grid units.
        for first, increase in ((0, 1.5), (2, 1.5), (4, .75)):
            assert abs(rows[first+1]["Next"] - rows[first]["Next"] - increase) < .005
        for row in rows[4:6]:
            assert abs(row["Next"] - row["Caption"] - 2) < .005
        assert abs(rows[6]["Side"] - rows[6]["Middle"]) < .02
        assert abs(rows[7]["Side"] - rows[7]["Last"]) < .005
        for row in rows[8:]:
            assert abs(row["Beside"] - row["First"]) < .005
        for row in rows[9:]:
            assert abs(row["Next"] - rows[8]["Next"]) < .005


def check_geometry(work, env):
    compile_case(CASES / "geometry.tex", work, env)
    with pdf.open(work / "geometry.pdf") as doc:
        assert len(doc) == 4
        for page in doc:
            grid = page.rect.width / 32
            assert abs(page.rect.height - 18 * grid) < .05
            top = (2 if page.number == 0 else 4) * grid
            coords = doc.xref_get_key(page.xref, "NBeamerBody")[1]
            bounds = tuple(map(float, coords.strip("[]").split()))
            for actual, expected in zip(bounds, (2*grid, 2*grid, 30*grid, page.rect.height-top), strict=True):
                assert abs(actual - expected) < .05
            marker, = [span for block in page.get_text("dict")["blocks"]
                       for line in block.get("lines", []) for span in line["spans"]
                       if span["text"] == "Marker"]
            assert abs(marker["origin"][1] - top - .75*grid) < .05

        image, = doc[2].get_image_info()
        left, top = image["bbox"][:2]
        assert abs(left - 2*grid) < .05 and abs(top - 4*grid) < .05
        rules = [path["rect"] for path in doc[3].get_drawings()
                 if path["rect"].height < .01 and path["rect"].width > grid]
        assert len(rules) == 3
        column_width = .30 * (doc[3].rect.width - 4*grid)
        caption, = doc[3].search_for("Caption")
        for rule in rules:
            assert abs(rule.x0 - left) < .05 and abs(rule.width - column_width) < .05
            assert abs((caption.x0 + caption.x1 - rule.x0 - rule.x1) / 2) < .05


def check_margins(work, env):
    compile_case(CASES / "margins.tex", work, env, passes=3)
    with pdf.open(work / "margins.pdf") as doc:
        assert len(doc) == 7
        baselines = []
        for page in doc.pages(0, 6):
            grid = page.rect.width / 32
            has_grid = any(path["rect"].width > 31 * grid and
                           abs((path["width"] or 0) - .2) < .02 for path in page.get_drawings())
            assert has_grid == (page.number != 1), page.number
            top = (4 if page.number < 3 else 2) * grid
            left, right = grid, page.rect.width - 4 * grid
            coords = doc.xref_get_key(page.xref, "NBeamerBody")[1]
            for actual, expected in zip(map(float, coords.strip("[]").split()),
                                        (left, 2*grid, right, page.rect.height-top), strict=True):
                assert abs(actual - expected) < .05, (page.number, actual, expected)
            bounds = pdf.Rect(left, top, right, page.rect.height-2*grid)
            assert any(max(abs(a-b) for a, b in zip(path["rect"], bounds)) < .05
                       for path in page.get_drawings()), page.number
            spans = {span["text"].strip(): span for block in page.get_text("dict")["blocks"]
                     for line in block["lines"] for span in line["spans"]}
            assert abs(spans["Left"]["origin"][0] - left) < .05
            assert abs(spans["Right"]["bbox"][2] - right) < .5
            if page.number < 3:
                title, = page.search_for("Alignment")
                assert abs(title.x0 - left) < .05, (page.number, title, left)
            if page.number == 1:
                clips = [path["scissor"] for path in page.get_drawings(extended=True)
                         if path["type"] == "clip" and path["scissor"].y1 < top]
                assert any(abs(box.x0 - left) < .05 and abs(box.x1 - right) < .05 for box in clips), clips
            baselines.append(spans["Left"]["origin"][1])
        for group, top in ((baselines[:3], 4*grid), (baselines[3:], 2*grid)):
            first, center, bottom = group
            assert abs(first - top - .75*grid) < .05
            assert first + 2*grid < center < bottom - 2*grid

        # Four internal dividers end one grid inside the effective right edge.
        dividers = [path["rect"] for path in doc[6].get_drawings()
                    if path["rect"].height < .01 and path["rect"].width > grid]
        assert len(dividers) == 4
        for divider in dividers:
            assert abs(divider.x0 - (left + 12*grid)) < .05
            assert abs(divider.x1 - (right - grid)) < .05
