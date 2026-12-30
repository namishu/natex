from pathlib import Path

import pymupdf as pdf

from support.compile import compile_case
from support.environment import run
from support.pdf import CHECK

CASES = Path(__file__).with_name("cases")


def check_pages(work, env):
    # The populated contents page changes subsequent PGF picture IDs on pass two.
    compile_case(CASES / "pages.tex", work, env, passes=3)
    with pdf.open(work / "pages.pdf") as doc:
        assert len(doc) == 4
        for i, role in enumerate(("/Title", "/Contents", "/Section")):
            assert doc.xref_get_key(doc[i].xref, "NBeamerPage") == ("name", role)
        assert "checked 1/4 pages, 3 exempt" in run([*CHECK, "pages.pdf"], work, env)
        cover = doc[0]
        grid = cover.rect.width / 32
        # The cover diagram in docs/design places each field in a grid band.
        for marker, top, bottom in (("TitleMarker", 3, 7), ("SecondaryMarker", 7, 9),
                                    ("AuthorMarker", 11, 13), ("InstituteMarker", 13, 14)):
            box, = cover.search_for(marker)
            assert abs(box.x0 - 3 * grid) < .05, (marker, box)
            assert top * grid <= box.y0 < box.y1 <= bottom * grid, (marker, box)
        date, = [pdf.Rect(word[:4]) for word in cover.get_text("words")
                 if word[4].replace("‑", "-") == "2026-11-25"]
        assert abs(date.x1 - 29 * grid) < .05 and 15 * grid <= date.y0 < date.y1 <= 16 * grid, date
        contents, section = doc[1], doc[2]
        heading, first = sorted(contents.search_for("Section1"), key=lambda box: box.x0)
        section_heading, = section.search_for("Section1")
        assert max(abs(a-b) for a, b in zip(heading, section_heading)) < .05
        # Text boxes can have different glyph heights. Compare baseline origins.
        entries = [span for block in contents.get_text("dict")["blocks"]
                   for line in block["lines"] for span in line["spans"]
                   if span["origin"][0] >= first.x0 - .05]
        entries.sort(key=lambda span: span["origin"][1])
        assert [span["text"] for span in entries] == ["Section1", "Section2", "Section3", "Section4", "Section5"]
        assert not contents.search_for("Section6")
        for previous, current in zip(entries, entries[1:]):
            assert abs(current["origin"][1] - previous["origin"][1] - 2 * grid) < .1


def check_navigation_width(work, env):
    log = compile_case(CASES / "navigation-width.tex", work, env, passes=3)
    for field in ("Contents heading", "Contents entry", "Section heading"):
        assert log.count(field + " exceeds its line width") == 1, field
    with pdf.open(work / "navigation-width.pdf") as doc:
        for page, bounds in zip(doc, (((3, 12), (15, 29)), ((3, 29),)), strict=True):
            grid = page.rect.width / 32
            clips = [path["scissor"] for path in page.get_drawings(extended=True)
                     if path["type"] == "clip"]
            for left, right in bounds:
                assert any(abs(box.x0 - left * grid) < .05 and abs(box.x1 - right * grid) < .05
                           for box in clips), (bounds, clips)


def check_truncation(work, env):
    for fixture, warnings, widths in (
        ("title-width.tex", {"Cover title": 1, "Frame title": 1}, (26, 28)),
        ("caption-width.tex", {"Image caption 1": 2}, (12.5, 5)),
    ):
        source = CASES / fixture
        log = compile_case(source, work, env, passes=2)
        assert log.count("exceeds its line width") == sum(warnings.values()), log
        if fixture == "title-width.tex":
            assert log.count("Frame subtitle ignored") == 2
        for field, count in warnings.items():
            assert log.count(field + " exceeds its line width") == count, field
        with pdf.open(work / source.with_suffix(".pdf").name) as doc:
            for index, units in enumerate(widths):
                page = doc[index]
                grid = page.rect.width / 32
                vertical = fixture == "caption-width.tex" and index == 1
                clips = [d["scissor"] for d in page.get_drawings(extended=True)
                         if d["type"] == "clip"]
                field, = [r for r in clips if abs((r.height if vertical else r.width) - units * grid) < .05
                          and (r.width if vertical else r.height) < 2 * grid]
                # Read just the visible field. Its prefix fits on one line and its suffix is clipped.
                lines = [line for block in page.get_text("dict", clip=field + (-.1, -.1, .1, .1))["blocks"]
                         for line in block.get("lines", [])]
                line, = lines
                visible = "".join(span["text"] for span in line["spans"])
                assert visible.startswith("Start WWWW"), visible
                # Inspect the whole rendered page: restricting extraction to the field
                # alone could hide an overflowing suffix from the test itself.
                pixels = page.get_pixmap(matrix=pdf.Matrix(2, 2), colorspace=pdf.csRGB).samples
                assert not any(r > g + 64 for r, g in zip(pixels[0::3], pixels[1::3])), (fixture, index)
            assert len(doc) == (2 if fixture == "caption-width.tex" else 4)
            if fixture == "title-width.tex":
                assert "Hidden" not in doc[3].get_text()
            short_pages = doc if fixture == "caption-width.tex" else doc.pages(2, 4)
            for page in short_pages:
                assert page.search_for("Short"), page.number
