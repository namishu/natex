from pathlib import Path

import pymupdf as pdf

from support.compile import compile_case
from support.environment import run
from support.pdf import BOUNDS, CHECK

CASES = Path(__file__).with_name("cases")


def check_overflow(work, env):
    compile_case(CASES / "overlay.tex", work, env)
    with pdf.open(work / "overlay.pdf") as doc:
        assert len(doc) == 2
        first, = doc[1].search_for("First line.")
        second, = doc[1].search_for("Second line.")
        def pixels(page, box):
            return page.get_pixmap(matrix=pdf.Matrix(3, 3), colorspace=pdf.csGRAY, clip=box).samples
        before, after = (pixels(page, first) for page in doc)
        assert min(before) < 128 and before == after, "First line moved or disappeared"
        assert min(pixels(doc[0], second)) == 255 and min(pixels(doc[1], second)) < 128, "Reveal failed"
    # Identical out-of-bounds ink is hidden on step one and visible on step two.
    overlay_log = run([*CHECK, "overlay.pdf"], work, env, expected=1)
    overflow, = [line for line in overlay_log.splitlines() if "body clipped:" in line]
    assert "page 2, frame 1" in overflow and "body clipped: right" in overflow, overflow
    compile_case(CASES / "overflow.tex", work, env)
    for command, expected in ((BOUNDS, 0), (CHECK, 1)):
        log = run([*command, "overflow.pdf"], work, env, expected=expected)
        assert "Class nbeamer Warning: page 1, frame 1" in log and "body clipped: right" in log, log
