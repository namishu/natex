from pathlib import Path

import pymupdf as pdf

from support.compile import compile_case
from support.environment import run
from support.pdf import BOUNDS, CHECK


def check_overflow(work, env):
    source = Path(__file__).with_name("cases") / "overflow.tex"
    compile_case(source, work, env)
    path = work / "overflow.pdf"
    original = path.read_bytes()
    for command, expected in ((BOUNDS, 0), (CHECK, 1)):
        log = run([*command, path], work, env, expected=expected)
        assert path.read_bytes() == original
        if command == CHECK:
            assert "checked 4/4 pages" in log, log
        warnings = [line for line in log.splitlines() if "ink outside layout" in line]
        sides = [(2, "right"), (3, "left"), (4, "bottom")]
        for line, (page, side) in zip(warnings, sides, strict=True):
            assert f"Class narticle Warning: page {page}," in line and side in line, log
    with pdf.open() as blank:
        blank.new_page()
        blank.save(work / "untagged.pdf")
    assert "checked 0/1" in run([*CHECK, "untagged.pdf"], work, env, expected=1)
