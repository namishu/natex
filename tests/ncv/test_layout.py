import re
from pathlib import Path

import pymupdf as pdf

from support.compile import compile_case
from support.environment import ROOT, run
from support.pdf import CHECK

CASES = Path(__file__).with_name("cases")


def check_example(work, env):
    compile_case(ROOT / "docs/ncv/ncv.tex", work, env)
    run([*CHECK, work / "ncv.pdf"], work, env)
    with pdf.open(work / "ncv.pdf") as doc:
        # Grid lines and the full-height body frame are debugging aids.
        for page in doc:
            assert not any(d["rect"].height > page.rect.height / 2 for d in page.get_drawings())
        assert len(doc) == 2
        doc.xref_set_key(doc[1].xref, "NCVLayout", "null")
        doc.save(work / "missing-layout.pdf")
        log = run([*CHECK, "missing-layout.pdf"], work, env, expected=1)
        assert "page 2: missing natex layout" in log and "checked 1/2 pages" in log
        assert all(not page.get_links() for page in doc)
        assert doc.xref_get_key(doc.pdf_catalog(), "Lang")[1] == "zh-CN"
        citations = " ".join(doc[1].get_text().split())
        assert all(text in citations for text in
                   ("Chu Xia, Shu He, Yuan Shan", "中国发明专利"))
        assert re.findall(r"\[\d+\]", citations) == ["[1]", "[2]", "[3]"]
        fields = [s for b in doc[1].get_text("dict")["blocks"]
                  for line in b.get("lines", []) for s in line["spans"]]
        labels = [s["origin"] for s in fields if re.fullmatch(r"\[\d+\]", s["text"])]
        assert "伯牙、远山、初夏" in citations.replace(" ", "")
        names = [s["origin"] for s in fields if s["text"].startswith(("Chu", "伯牙"))]
        for (x, y), (left, top) in zip(names, labels, strict=True):
            assert abs((x - left) * 25.4 / 72 - 7.5) < .1
            assert abs(y - top) < .1
        spans = [s for b in doc[0].get_text("dict", flags=pdf.TEXTFLAGS_TEXT)["blocks"]
                 for line in b["lines"] for s in line["spans"]]
        def baseline(text):
            # The usage examples can repeat text from later education and skills rows.
            return next(s["origin"][1] for s in reversed(spans) if text in s["text"]) * 25.4 / 72

        # Section baselines use 70% of a 1.5-cell row, body text 70% of one.
        # The gap from a body row to the next heading is a full cell.
        for heading, first_line in [("工作经历", "纳米树研究室"), ("教育经历", "Service"),
                                    ("专业技能", "设计方法")]:
            assert abs(baseline(first_line) - baseline(heading) - (2.7 + 3 + 4.2)) < .1
        assert abs(baseline("专业技能") - baseline("中国美术学院") - (1.8 + 6 + 6.3)) < .1
        assert abs(baseline("中国美术学院") - baseline("Service") - 9) < .1
        for first, count in [("Service", 1), ("视觉传达设计", 1), ("用户访谈", 2),
                             ("Figma", 2), ("HTML", 2)]:
            dots = [s for s in spans if s["text"].strip() == "·"
                    and abs(s["origin"][1] * 25.4 / 72 - baseline(first)) < .1]
            assert len(dots) == count and all(s["color"] == 0x686868 for s in dots)
        assert any(s["color"] == 0 and "纳米树网站" in s["text"]
                   for s in spans)


def check_english(work, env):
    source = CASES / "english.tex"
    log = compile_case(source, work, env)
    assert "Overfull" not in log
    path = (work / source.name).with_suffix(".pdf")
    run([*CHECK, path], work, env)
    with pdf.open(path) as doc:
        assert len(doc) == 2
        # The body starts below the profile on page one only.
        for page, start in zip(doc, (34.5, 19.5)):
            borders = [d["rect"].y0 * 25.4 / 72 for d in page.get_drawings()
                       if abs(d["rect"].width * 25.4 / 72 - 174) < .3
                       and d["rect"].height < .1]
            assert abs(borders[0] - start) < .1
            assert abs(borders[1] - 277.5) < .1
            assert abs(borders[-2] - borders[0]) < .1
            assert abs(borders[-1] - borders[-2] - 9) < .2
        spans = {s["text"].strip(): s for b in doc[0].get_text("dict")["blocks"]
                 for line in b.get("lines", []) for s in line["spans"]}
        label, entry, date = [spans[k]["origin"] for k in ("Education", "University", "2025")]
        assert abs(label[0] - entry[0]) < .5 and entry[0] < date[0]
        assert label[1] < entry[1] and abs(date[1] - entry[1]) < 0.5
        fields = [spans[key]["origin"] for key in ("University", "Design", "London", "2025")]
        assert all(abs(y - entry[1]) < .5 for x, y in fields)
        assert all(a[0] < b[0] for a, b in zip(fields, fields[1:]))
        assert spans["Honours"]["color"] == 0xB55F5F
        assert all(word in doc[1].get_text() for word in ("Work", "Analyst", "Summary"))


def check_limits(work, env):
    source = work / "limits.tex"
    for content, reason in [
        (r"\begin{profile}\name{\hspace{30\natexgrid}}\end{profile}", "Name is wider"),
        (r"\begin{profile}\name{ }\end{profile}", "Missing name"),
        (r"Text\begin{profile}\name{Alex}\end{profile}", "Profile must come first"),
        (r"\begin{profile}\name{A}\end{profile}" * 2, "Duplicate profile"),
        (r"\section{ }", "Missing section title"),
        (r"\section{\hspace{25\natexgrid}\kern1pt}", "Section title is too wide"),
        (r"\cvitem{ }{X}", "Missing CV label"),
        (r"\cvitem{Skills}{X, ,Y}", "Missing CV item 2"),
        (r"\cvitem{Skills}{}", "Missing CV item 1"),
        (r"\entry{title={A},subtitle={X,}}", "Missing Subtitle item 2"),
        (r"\entry{title={A\\B}}", "Entry title must fit"),
        (r"\entry{title={\rule{1pt}{2\natexgrid}}}", "Entry exceeds one row"),
        (r"\entry{title={A},date={\hspace{12\natexgrid}\kern1pt}}", "Entry metadata exceeds"),
        (r"\entry{title={\hspace{16\natexgrid}\kern1pt},date={\hspace{12\natexgrid}}}", "Entry is too wide"),
        (r"\entry{title={\hspace{20\natexgrid}},subtitle={\hspace{9\natexgrid}}}", "Entry is too wide"),
        (r"\section{\hspace{28\natexgrid}}", "Section title is too wide"),
        (r"\section{A\\B}", "Section title must fit"),
        (r"\subsection*{Title}", r"\subsection is not supported"),
        (r"\subsubsection[Short]{Title}", r"\subsubsection is not supported"),
        (r"\cvitem{\hspace{28\natexgrid}}{X}", "CV label is too wide"),
        (r"\cvitem{Skills}{A, \hspace{28\natexgrid}}", "CV item 2 is too wide"),
        (r"\entry{title={A},subtitle={\hspace{27\natexgrid}},date={2026}}",
         "Subtitle item 1 is too wide"),
    ]:
        source.write_text(r"\documentclass{ncv}\begin{document}" + content + r"\end{document}")
        assert reason in compile_case(source, work, env, expected=1), content
