from pathlib import Path

import pymupdf as pdf

from support.compile import compile_case

CASES = Path(__file__).with_name("cases")


def check_running_lines(work, env):
    compile_case(CASES / "running.tex", work, env)
    mm = 72 / 25.4
    with pdf.open(work / "running.pdf") as doc:
        assert len(doc) == 3
        for page in doc:
            for y, labels in [(13.5, ("Left", "Middle", ("1", "2", "1")[page.number])),
                              (283.5, ("Alpha", "Beta", "Gamma"))]:
                for i, label in enumerate(labels):
                    hits = page.search_for(label)
                    if (page.number == 0 and y == 13.5) or (page.number == 2 and i == 1):
                        assert not hits
                        continue
                    rect, = hits
                    x = (rect.x0, (rect.x0 + rect.x1) / 2, rect.x1)[i]
                    assert abs(x / mm - (24, 105, 186)[i]) < .1
                    assert abs((rect.y0 + rect.y1) / (2 * mm) - y) < .4


def check_footnotes(work, env):
    compile_case(CASES / "footnotes.tex", work, env)
    mm = 72 / 25.4
    with pdf.open(work / "footnotes.pdf") as doc:
        assert len(doc) == 2
        for page in doc:
            rule, = [d for d in page.get_drawings() if abs(d["rect"].width - 36 * mm) < .1]
            assert abs(rule["rect"].x0 - 24 * mm) < .1
            assert abs(rule["width"] - .4) < .02
            spans = [s for b in page.get_text("dict")["blocks"] for line in b.get("lines", [])
                     for s in line["spans"] if s["text"].startswith(("First", "Continuation", "Second", "Last"))]
            assert len(spans) == (3 if page.number == 0 else 1)
            assert all(abs(s["size"] - 9) < .1 for s in spans)
            baselines = [s["origin"][1] / mm for s in spans]
            assert abs(baselines[-1] - 270.15) < .1
            if page.number == 0:
                assert abs(baselines[1] - baselines[0] - 4.5) < .1
                assert abs(baselines[2] - baselines[1] - 6) < .1
            else:
                figure, = page.search_for("Bottom float")
                assert figure.y1 < rule["rect"].y0
