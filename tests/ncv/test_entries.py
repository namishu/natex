from pathlib import Path

import pymupdf as pdf

from support.compile import compile_case
from support.environment import run
from support.pdf import CHECK

CASES = Path(__file__).with_name("cases")


def check_publications(work, env):
    source = CASES / "publications.tex"
    compile_case(source, work, env)
    with pdf.open((work / source.name).with_suffix(".pdf")) as doc:
        text = " ".join(doc[0].get_text().split())
        assert text == ("[1] Alex. Reading? Journal (2025). "
                        "[2] Lee (2024), Notes – manuscript "
                        "[3] Kim. Layout. Review."), text
        fields = [s for b in doc[0].get_text("dict")["blocks"]
                  for line in b.get("lines", []) for s in line["spans"]]
        assert any("Alex" in s["text"] and s["color"] == 0x154F91 for s in fields)
        assert any("Reading" in s["text"] and "Bold" in s["font"] for s in fields)
        assert any("Journal" in s["text"] and s["color"] == 0x686868 for s in fields)


def check_skills(work, env):
    source = CASES / "items.tex"
    assert "Overfull" not in compile_case(source, work, env)
    with pdf.open((work / source.name).with_suffix(".pdf")) as doc:
        page = doc[0]
        assert page.search_for("Art, Design") and page.search_for("Gamma, Delta")
        label, first, last = [page.search_for(t)[0] for t in ("X", "Alpha", "Gamma")]
        assert abs((first.x0 - label.x1) * 25.4 / 72 - 6) < .1
        assert abs(first.x0 - last.x0) < .1 and last.y0 > first.y0
        assert len(page.search_for("·")) == 2


def check_entries(work, env):
    source = work / "entries.tex"
    prefix = r"""\documentclass{ncv}
\begin{document}
\entry{location={Boston, MA}, title={First}, subtitle={Design}, date={2025}}
"""
    source.write_text(prefix + r"\entry{title={Second}}\end{document}")
    compile_case(source, work, env)
    with pdf.open((work / source.name).with_suffix(".pdf")) as doc:
        text = doc[0].get_text()
        for field in ("First", "Second", "Boston, MA", "Design", "2025"):
            assert text.count(field) == 1, text

    for fields in ("date={2026}", "title={}", "title={   }"):
        source.write_text(prefix + r"\entry{" + fields + r"}\end{document}")
        assert "Missing entry title" in compile_case(source, work, env, expected=1)


def check_skill_height(work, env):
    source = work / "skill-height.tex"
    section = r"\section{Skills}"
    entry = r"\entry{title={Tools}}"
    pages = []
    counts = []
    for heading, count, fits in [
        ("", 43, True), ("", 44, False), ("", 50, False),
        (section, 41, True), (section, 42, False),
        (section + entry, 39, True), (section + entry, 40, False),
    ]:
        items = ",".join([r"\makebox[100mm]{Test}"] * count)
        body = heading + r"\cvitem{Group}{" + items + "}"
        if fits:
            pages.append(body)
            counts.append(count)
        else:
            # Each rejection must stop its own compilation with the expected error.
            source.write_text(r"\documentclass{ncv}\begin{document}" + body + r"\end{document}")
            assert "CV item exceeds one page" in compile_case(source, work, env, expected=1)

    source.write_text(r"\documentclass{ncv}\begin{document}" +
                      r"\newpage".join(pages) + r"\end{document}")
    assert "Overfull" not in compile_case(source, work, env)
    path = source.with_suffix(".pdf")
    run([*CHECK, path], work, env)
    with pdf.open(path) as doc:
        assert [page.get_text().count("Test") for page in doc] == counts
