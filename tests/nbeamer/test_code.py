from pathlib import Path

import pymupdf as pdf

from support.compile import compile_case
from support.environment import run
from support.pdf import CHECK

CASES = Path(__file__).with_name("cases")


def check_code(work, env):
    compile_case(CASES / "code.tex", work, env)
    with pdf.open(work / "code.pdf") as doc:
        assert len(doc) == 3
        def body_lines(page):
            # The fixture uses one titled frame per page. Exclude its heading.
            grid = page.rect.width / 32
            return [line for block in page.get_text("dict")["blocks"]
                    for line in block.get("lines", []) if line["bbox"][1] >= 4 * grid]

        def line_text(line):
            return "".join(span["text"] for span in line["spans"])

        def check_row(line, row, grid):
            for span in line["spans"]:
                assert abs(span["origin"][1] - row * grid) < .05, (span["text"], row)

        page = doc[0]
        grid = page.rect.width / 32
        lines = body_lines(page)
        assert [line_text(line) for line in lines] == [r"Before \alpha{X} { after.", "First", "Last", "After"]
        for line, row in zip(lines, (4.75, 6.75, 8.75, 10.75), strict=True):
            check_row(line, row, grid)

        page = doc[1]
        grid = page.rect.width / 32
        marker, *wrapped, after = body_lines(page)
        assert line_text(marker) == "Marker" and line_text(after) == "After"
        check_row(marker, 4.75, grid)
        assert len(wrapped) > 1
        assert " ".join(map(line_text, wrapped)) == "First word word word word Last"
        # The six-grid column ends at the right body margin, two grids from the edge.
        right = page.rect.width - 2 * grid
        for index, line in enumerate(wrapped):
            check_row(line, 4.75 + index, grid)
            assert right - 6 * grid - .05 <= line["bbox"][0] < line["bbox"][2] <= right + .05, line
        check_row(after, 4.75 + len(wrapped) + 1, grid)

        page = doc[2]
        grid = page.rect.width / 32
        definition, statement = body_lines(page)
        assert line_text(definition) == "def twice(x):" and line_text(statement) == "return 2 * x"
        check_row(definition, 4.75, grid)
        check_row(statement, 5.75, grid)
        keyword = definition["spans"][0]
        function = definition["spans"][-1]
        assert function["color"] == 0xff0000, function
        returned = statement["spans"][0]
        for span, token in ((keyword, "def"), (returned, "return")):
            assert span["text"] == token and span["flags"] & pdf.TEXT_FONT_BOLD, span
        assert function["text"] == "twice(x):" and not function["flags"] & pdf.TEXT_FONT_BOLD, function
        advance = (function["bbox"][2] - function["bbox"][0]) / len(function["text"])
        indent = returned["origin"][0] - keyword["origin"][0]
        assert abs(indent - 4 * advance) < .05, (indent, advance)
    run([*CHECK, "code.pdf"], work, env)
