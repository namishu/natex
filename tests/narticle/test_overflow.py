from pathlib import Path

import pymupdf as pdf

from support.compile import compile_case
from support.environment import run
from support.pdf import CHECK


def check_overflow(work, env):
    source = Path(__file__).with_name("cases") / "overflow.tex"
    compile_case(source, work, env)
    path = work / "overflow.pdf"
    original = path.read_bytes()
    log = run([*CHECK, path], work, env, expected=1)
    assert path.read_bytes() == original
    assert "checked 4/4 pages" in log, log
    warnings = [line for line in log.splitlines() if "ink outside layout" in line]
    for line, (page, side) in zip(warnings, [(2, "right"), (3, "left"), (4, "bottom")], strict=True):
        assert f"page {page}," in line and side in line, log
    with pdf.open() as blank:
        blank.new_page()
        blank.save(work / "untagged.pdf")
    assert "checked 0/1" in run([*CHECK, "untagged.pdf"], work, env, expected=1)
