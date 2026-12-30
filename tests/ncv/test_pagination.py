from pathlib import Path

import pymupdf as pdf

from support.compile import compile_case
from support.environment import run
from support.pdf import BOUNDS, CHECK

CASES = Path(__file__).with_name("cases")


def check_pagination(work, env):
    source = CASES / "pagination.tex"
    assert "Overfull" not in compile_case(source, work, env)
    run([*CHECK, (work / source.name).with_suffix(".pdf")], work, env)
    with pdf.open((work / source.name).with_suffix(".pdf")) as doc:
        assert len(doc) == 9
        assert sum(doc[i].get_text().count("Entry") for i in (1, 2)) == 35
        top = doc[1].search_for("Entry")[0].y0
        for i, words in [(2, ["Entry"]), (4, ["Position", "Description"]),
                         (6, ["List", "Bullet"]), (8, ["Group", "Alpha", "Beta", "Gamma"])]:
            assert all(doc[i].search_for(word) for word in words)
            assert abs(doc[i].search_for(words[0])[0].y0 - top) < .1


def check_overflow(work, env):
    # Even without --strict, the latexmk PDF check rejects unbreakable body text.
    source = work / "overflow.tex"
    source.write_text(r"\documentclass{ncv}\begin{document}\mbox{" + "M" * 70 + r"}\end{document}")
    compile_case(source, work, env)
    for command in (BOUNDS, CHECK):
        output = run([*command, "overflow.pdf"], work, env, expected=1)
        assert "Class ncv Error: page 1, ink outside layout: right" in output, output
