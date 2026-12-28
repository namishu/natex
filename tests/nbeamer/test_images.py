from pathlib import Path

import pymupdf as pdf

from support.compile import compile_case
from support.environment import run
from support.pdf import CHECK

CASES = Path(__file__).with_name("cases")


def check_image_heights(work, env):
    source = work / "image-heights.tex"
    cases = [(4, 8, 8), (4, 4, 6.25), (4, 7, 7), (4, 12, 12),
             (4, 20, 12), (2, 8, 12)]
    frames = []
    for columns, requested, actual in cases:
        frames.append("\n".join([
            r"\begin{frame}{Height}",
            rf"\begin{{nimagegrid}}[rows=1,columns={columns},height={requested}]",
            r"\nimage{wide.png}" * columns, r"\end{nimagegrid}",
            "After" if actual < 12 else "", r"\end{frame}"]))
    def document(body):
        return "\n".join([r"\documentclass[fontset=fandol]{nbeamer}",
                          r"\usepackage{nbeamer-images}", r"\begin{document}",
                          body, r"\end{document}"])
    source.write_text(document("\n".join(frames)))
    log = compile_case(source, work, env)
    for warning in ("height=4 raised", "height=20 limited", "height=8 ignored"):
        assert log.count(warning) == 1, warning
    assert log.count("rows=1, columns=4: valid height=7..12") == 2
    assert "rows=1, columns=2: omit height" in log
    with pdf.open(source.with_suffix(".pdf")) as doc:
        for page, (columns, _, actual) in zip(doc, cases, strict=True):
            grid = page.rect.width / 32
            cells = [d["scissor"] for d in page.get_drawings(extended=True)
                     if d["type"] == "clip" and d["scissor"].width < 14 * grid]
            assert len(cells) == columns
            assert all(abs(cell.y0 / grid - 4) < .005 and
                       abs(cell.height / grid - actual) < .005 for cell in cells)
            if actual < 12:
                after, = page.search_for("After")
                assert cells[0].y1 <= after.y0 < 16 * grid
    for option in ("rows=1", "columns=4"):
        source = work / f"missing-{option.split('=')[0]}.tex"
        source.write_text(document(frames[0].replace(option + ",", "")))
        assert "Missing required option " + option.split("=")[0] in compile_case(
            source, work, env, expected=1)
    for key, old, invalid in (("height", 8, "1.5"), ("columns", 4, "2.5"), ("rows", 1, "abc")):
        source = work / f"invalid-{key}.tex"
        source.write_text(document(frames[0].replace(f"{key}={old}", f"{key}={invalid}")))
        assert f"positive integer for {key}" in compile_case(source, work, env, expected=1)


def check_image_grids(work, env):
    compile_case(CASES / "grids.tex", work, env)
    run([*CHECK, "grids.pdf"], work, env)
    with pdf.open(work / "grids.pdf") as doc:
        for page, (rows, columns) in zip(doc, ((1, 2), (2, 2), (2, 4), (2, 3)), strict=True):
            images = page.get_image_info()
            assert len(images) == rows * columns
            body = doc.xref_get_key(page.xref, "NBeamerBody")[1]
            coords = list(map(float, body.strip("[]").split()))
            grid = page.rect.width / 32
            expected = [2*grid, 2*grid, 30*grid, page.rect.height-(2 if page.number == 2 else 4)*grid]
            assert all(abs(a-b) < .03 for a, b in zip(coords, expected, strict=True))
            # An auto-height grid spans the body. Cells are uniform, ordered
            # left-to-right and top-to-bottom, with space between neighbours.
            cells = [path["scissor"] for path in page.get_drawings(extended=True)
                     if path["type"] == "clip" and path["scissor"].width < 28 * grid - .05]
            assert len(cells) == len(images)
            body_top = (2 if page.number == 2 else 4) * grid
            gap = (1 if columns == 4 else 2) * grid
            width = (28 * grid - (columns - 1) * gap) / columns
            height = (page.rect.height - 2 * grid - body_top - (rows - 1) * grid) / rows
            dx, dy = width + gap, height + grid
            for i, (cell, image) in enumerate(zip(cells, images, strict=True)):
                row, col = divmod(i, columns)
                x, y = 2 * grid + col * dx, body_top + row * dy
                target = (x, y, x + width, y + height)
                assert max(abs(a-b) for a, b in zip(cell, target)) < .05, (i, cell, target)
                # The alternating wide and tall inputs must cover their own cell.
                iw, ih = (120, 30) if i % 2 == 0 else (30, 120)
                assert (image["width"], image["height"]) == (iw, ih)
                scale = max(width / iw, height / ih)
                box = pdf.Rect(image["bbox"])
                assert abs(box.width - iw * scale) < .05 and abs(box.height - ih * scale) < .05
                assert abs((box.x0 + box.x1 - cell.x0 - cell.x1) / 2) < .1
                assert abs((box.y0 + box.y1 - cell.y0 - cell.y1) / 2) < .1
        captions = [span for block in doc[3].get_text("dict")["blocks"]
                    for line in block.get("lines", []) for span in line["spans"]
                    if span["text"] in ("Wide", "Tall")]
        captions.sort(key=lambda span: span["bbox"][0])
        assert [span["text"] for span in captions] == ["Wide", "Tall"]
        labels = [d["rect"] for d in doc[3].get_drawings()
                  if abs((d.get("fill_opacity") or 0) - .8) < .001]
        assert len(labels) == 2
        for col, (label, caption) in enumerate(zip(sorted(labels, key=lambda r: r.x0), captions, strict=True)):
            # The first two cells are eight grids wide with a two-grid gutter.
            assert abs((label.x0 + label.x1) / 2 - (6 + 10 * col) * grid) < .05
            assert label.contains(pdf.Rect(caption["bbox"])), (caption["text"], label)
            assert abs((label.y0 + label.y1) / 2 - 8.5 * grid) < .05
            assert label.y0 >= 4 * grid and label.y1 <= 9.5 * grid
    assert "capacity exceeded" in compile_case(CASES / "capacity.tex", work, env, expected=1)
