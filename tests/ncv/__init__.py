import re
import shutil

import pymupdf as pdf

from support.compile import compile_case
from support.environment import ROOT, run
from support.pdf import CHECK, test_asset


def run_suite(work, env, package):
    shutil.copyfile(ROOT / "docs/ncv/chuxia.png", work / "chuxia.png")
    # Match the real portrait aspect ratio for layout tests.
    test_asset(work / "avatar.png", 75, 105)
    failures = []
    for check in (check_example, check_photos, check_publications, check_contacts, check_urls,
                  check_skills, check_skill_height, check_english, check_profile,
                  check_contact_flow, check_limits, check_pagination, check_overflow,
                  check_entries, check_centering):
        try:
            check(work, env)
        except Exception as error:
            error.add_note(check.__name__)
            failures.append(error)
    if failures:
        raise ExceptionGroup("ncv regression failures", failures)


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


def check_photos(work, env):
    # Only the green 3:4 region should survive the crop.
    for ext, width, height, left in (("png", 180, 120, 45), ("jpg", 90, 240, 0),
                                     ("jpeg", 90, 120, 0), ("pdf", 180, 120, 45)):
        photo = work / f"portrait.{ext}"
        with pdf.open() as fixture:
            page = fixture.new_page(width=width, height=height)
            page.draw_rect(page.rect, color=None, fill=(1, 0, 0))
            page.draw_rect((left, 0, left + 90, 120), color=None, fill=(0, 1, 0))
            if ext == "pdf":
                fixture.save(photo)
            else:
                page.get_pixmap().save(photo)
        source = work / "crop.tex"
        source.write_text(r"""\documentclass{ncv}
\begin{document}
\begin{profile}
  \name{Alex}\role{Designer}\location{London}
  \photo{PHOTO}
\end{profile}
\end{document}
""".replace("PHOTO", photo.name))
        compile_case(source, work, env)
        with pdf.open(source.with_suffix(".pdf")) as doc:
            pix = doc[0].get_pixmap()
            colors = pix.color_count(colors=True)
            green = sum(n for (r, g, b), n in colors.items() if g > 220 and max(r, b) < 30)
            red = sum(n for (r, g, b), n in colors.items() if r > 220 and max(g, b) < 30)
            assert red < 50, (ext, red)
            area = 22.5 * 30 * (72 / 25.4) ** 2
            assert .85 * area < green < 1.05 * area, (ext, green)


def check_publications(work, env):
    source = work / "publications.tex"
    source.write_text(r"""\documentclass{ncv}
\begin{document}
\let\originalauthor\author
\let\originaltitle\title
\begin{publications}
  \item \author{\nemph{Alex}}\title{Reading?}\source{Journal (2025).}
  \item Lee (2024), \textit{Notes} -- manuscript
  \item \author{Kim.} \title{Layout} \source{Review}
\end{publications}
\ifx\author\originalauthor\else\errmessage{Author escaped}\fi
\ifx\title\originaltitle\else\errmessage{Title escaped}\fi
\ifdefined\source\errmessage{Source escaped}\fi
\end{document}
""")
    compile_case(source, work, env)
    with pdf.open(source.with_suffix(".pdf")) as doc:
        text = " ".join(doc[0].get_text().split())
        assert text == ("[1] Alex. Reading? Journal (2025). "
                        "[2] Lee (2024), Notes – manuscript "
                        "[3] Kim. Layout. Review."), text
        fields = [s for b in doc[0].get_text("dict")["blocks"]
                  for line in b.get("lines", []) for s in line["spans"]]
        assert any("Alex" in s["text"] and s["color"] == 0x154F91 for s in fields)
        assert any("Reading" in s["text"] and "Bold" in s["font"] for s in fields)
        assert any("Journal" in s["text"] and s["color"] == 0x686868 for s in fields)


def check_contacts(work, env):
    source = work / "contacts.tex"
    source.write_text(r"""\documentclass{ncv}
\begin{document}
\begin{profile}
  \name{Alex}
  \role{Designer}
  \location{London}
  \photo{avatar.png}
  \email{alex@example.com}
  \phone{137 0000 0000}
  \\
  \link{https://example.com/alex}
  \link{https://example.com/work}
\end{profile}
\end{document}
""")
    compile_case(source, work, env)
    with pdf.open(source.with_suffix(".pdf")) as doc:
        spans = [s for b in doc[0].get_text("dict", flags=pdf.TEXTFLAGS_TEXT)["blocks"]
                 for line in b["lines"] for s in line["spans"]]
        def baseline(text):
            return next(s["origin"][1] for s in spans if text in s["text"]) * 25.4 / 72

        email, phone = "alex@example.com", "137"
        labels = ["example.com/alex", "example.com/work"]
        assert abs(baseline(labels[0]) - baseline(email) - 6) < .1
        assert abs(baseline("London") - baseline("Designer")) < .1
        for address in (phone, email, *labels):
            assert any(s["text"] == address and s["font"].startswith("LMMono") for s in spans)
        assert "https://" not in doc[0].get_text()
        assert not doc[0].get_links()
        icons = [d for d in doc[0].get_drawings()
                 if d["type"] == "s" and any(item[0] == "c" for item in d["items"])]
        assert len(icons) == 6
        assert all(abs(d["width"] * 25.4 / 72 - .25) < .01 for d in icons)
        for icon, center in zip(icons, [33, 33, 40.5, 40.5, 46.5, 46.5]):
            assert all(abs(channel * 255 - 104) < 1 for channel in icon["color"])
            bounds = icon["rect"]
            assert abs((bounds.y0 + bounds.y1) / 2 * 25.4 / 72 - center) < .1
        image, = doc[0].get_image_info()
        box = pdf.Rect(image["bbox"])
        assert abs(box.width - 22.5 * 72 / 25.4) < .1
        # The embedded bitmap extends beyond the clipped 3:4 viewport.
        assert box.height >= 30 * 72 / 25.4 - .1
        frame = [d["rect"] for d in doc[0].get_drawings()
                 if abs(d["rect"].x0 - box.x0) < .5 and abs(d["rect"].width - box.width) < .5]
        assert abs(max(r.y1 for r in frame) - min(r.y0 for r in frame) - 30 * 72 / 25.4) < .5


def check_skills(work, env):
    source = work / "items.tex"
    source.write_text(r"""\documentclass{ncv}
\begin{document}
\makeatletter
\setbox0=\hbox{\small\ncv@separator}
\ifdim\wd0=\natexgrid\else\errmessage{Small separator width changed}\fi
\setbox0=\hbox{\Large\ncv@separator}
\ifdim\wd0=\natexgrid\else\errmessage{Large separator width changed}\fi
\makeatother
\entry{title={Studio}, subtitle={{Art, Design}, MA}}
\begin{minipage}{40mm}
\cvitem{X}{Alpha, Beta, {Gamma, Delta}}
\end{minipage}
\end{document}
""")
    assert "Overfull" not in compile_case(source, work, env)
    with pdf.open(source.with_suffix(".pdf")) as doc:
        page = doc[0]
        assert page.search_for("Art, Design") and page.search_for("Gamma, Delta")
        label, first, last = [page.search_for(t)[0] for t in ("X", "Alpha", "Gamma")]
        assert abs((first.x0 - label.x1) * 25.4 / 72 - 6) < .1
        assert abs(first.x0 - last.x0) < .1 and last.y0 > first.y0
        assert len(page.search_for("·")) == 2


def check_english(work, env):
    source = work / "english.tex"
    source.write_text(r"""\documentclass[language=en]{ncv}
\natexsetup{grid=true,boxes=true}
\begin{document}
\begin{profile}
  \name{Alex Lee}
\end{profile}
\ifdefined\location\errmessage{Profile fields escaped their scope}\fi
\section{Education}
\entry{date={2025}, subtitle={Design}, location={London}, title={University}}
\alert{Honours} \nmute{Note} \nemph{Award}
\cvitem{Skills}{Python, Julia}
\entry{date={2023}, title={Numerical methods}}
Description
\loop\ifdim\pagetotal<41\natexgrid
  Filler\par
\repeat
\section{Work}
\entry{date={2026}, title={Analyst}}
Summary
\end{document}
""")
    log = compile_case(source, work, env)
    assert "Overfull" not in log
    path = source.with_suffix(".pdf")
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


def check_profile(work, env):
    source = work / "profiles.tex"
    source.write_text(r"""\documentclass{ncv}
\begin{document}
\begin{profile}
  \name{Alex}
  \location{London}
  \email{alex@example.com}
  \link{https://example.com/alex}
\end{profile}
\end{document}
""")
    compile_case(source, work, env)
    with pdf.open(source.with_suffix(".pdf")) as doc:
        assert doc[0].get_text().split() == [
            "Alex", "London", "alex@example.com", "example.com/alex"]

        with_icons = doc[0].search_for("alex@example.com")[0]

    original = source.read_text().replace(r"\begin{document}", r"\begin{document}\natexsetup{icons=false}")
    source.write_text(original)
    compile_case(source, work, env)
    with pdf.open(source.with_suffix(".pdf")) as doc:
        words = doc[0].get_text("words")
        assert not doc[0].get_drawings()
        plain = doc[0].search_for("alex@example.com")[0]
        assert abs((with_icons.x0 - plain.x0) * 25.4 / 72 - 6) < .1
        assert abs(with_icons.y0 - plain.y0) < .1

    # Toggling boxes must not move text, even with a photo-free profile.
    source.write_text(original.replace(r"\begin{document}", r"\natexsetup{boxes=true}\begin{document}"))
    compile_case(source, work, env)
    with pdf.open(source.with_suffix(".pdf")) as doc:
        assert doc[0].get_text("words") == words
        edges = [d["rect"].y0 for d in doc[0].get_drawings()
                 if abs(d["rect"].width - 174 * 72 / 25.4) < 1 and d["rect"].height < .1]
        # Body frame, profile frame, name, location and one contact row.
        assert len(edges) == 10
        assert abs(edges[3] - edges[2] - 24 * 72 / 25.4) < .5


def check_contact_flow(work, env):
    # Three eight-cell links plus two gaps fit only without a photo.
    source = work / "flow.tex"
    urls = [f"example.com/contact{i:02}" for i in range(3)]
    contacts = "\n".join(r"\link{https://" + url + "}" for url in urls)
    def profile(content):
        source.write_text(r"""\documentclass{ncv}
\begin{document}
\begin{profile}
\name{Alex}
""" + content + r"""
\end{profile}
\section{Work}
Text
\end{document}
""")

    for photo in (False, True):
        profile((r"\photo{avatar.png}" if photo else "") + contacts)
        compile_case(source, work, env)
        with pdf.open(source.with_suffix(".pdf")) as doc:
            page = doc[0]
            positions = [page.search_for(url)[0] for url in urls]
            x, y = positions[0].tl
            assert abs(positions[1].y0 - y) < .1
            step = (positions[1].x0 - x) * 25.4 / 72 / 6
            assert abs(step - round(step)) < .01
            if photo:
                assert abs(positions[2].x0 - x) < .1
                assert abs(positions[2].y0 - y - 6 * 72 / 25.4) < .1
                assert abs(positions[2].y0 - bottom - 15 * 72 / 25.4) < .1
                assert abs(page.search_for("Work")[0].y0 - section - 15 * 72 / 25.4) < .1
            else:
                bottom = positions[2].y0
                section = page.search_for("Work")[0].y0
                assert abs(bottom - y) < .1

    for content, cells in [
        (r"\role{Designer}\location{London}\\", 3),
        (r"\photo{avatar.png}", 5),
        (r"\role{Designer}\phone{111}\\\phone{222}", 5),
        (contacts.replace("contact0", "longercontact0"), 3.5),
    ]:
        profile(content)
        compile_case(source, work, env)
        with pdf.open(source.with_suffix(".pdf")) as doc:
            actual = doc[0].search_for("Work")[0].y0
            assert abs(actual - section - (cells - 2.5) * 6 * 72 / 25.4) < .1, content

    for content, reason in [
        (r"\phone{111}\\\phone{222}\\\phone{333}", "exceeds two rows"),
        (r"\email{" + "x" * 110 + "@example.com}", "wider than the profile"),
        (r"\name{Bob}", "Duplicate profile name"),
        (r"\role{A}\role{B}", "Duplicate profile role"),
        (r"\location{A}\location{B}", "Duplicate profile location"),
        (r"\photo{a}\photo{b}", "Duplicate profile photo"),
        (r"\phone{  }", "Missing phone"),
        (r"\photo{avatar.png}\role{\hspace{22\natexgrid}}\location{X}", "Role and location is wider"),
        (r"\role{Design\\Research}", "must fit on one line"),
        (r"\phone{" + "1" * 100 + "}", "wider than the profile"),
        (r"\photo{avatar.png}\link{https://" + "a" * 80 + "}", "wider than the profile"),
    ]:
        profile(content)
        assert reason in compile_case(source, work, env, expected=1)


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


def check_pagination(work, env):
    source = work / "pagination.tex"
    source.write_text(r"""\documentclass{ncv}
\begin{document}
\section{\hspace{25\natexgrid}}
\entry{title={\hspace{16\natexgrid}},date={\hspace{12\natexgrid}}}
\newpage
\newcount\i
\loop\advance\i by 1\entry{title={Entry \the\i}}\ifnum\i<35\repeat
\newpage
\newcommand{\fillpage}{\loop\ifdim\pagetotal<40\natexgrid Filler\par\repeat}
\fillpage
\entry{title={Position}}
Description
\newpage
\fillpage
\entry{title={List}}
\begin{itemize}\item Bullet\end{itemize}
\newpage
\fillpage
\cvitem{Group}{\makebox[90mm]{Alpha},\makebox[90mm]{Beta},\makebox[90mm]{Gamma}}
\end{document}
""")
    assert "Overfull" not in compile_case(source, work, env)
    run([*CHECK, source.with_suffix(".pdf")], work, env)
    with pdf.open(source.with_suffix(".pdf")) as doc:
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
    output = run([*CHECK[:-1], source.with_suffix(".pdf")], work, env, expected=1)
    assert "Class ncv Error" in output and "right" in output


def check_entries(work, env):
    source = work / "entries.tex"
    prefix = r"""\documentclass{ncv}
\begin{document}
\entry{location={Boston, MA}, title={First}, subtitle={Design}, date={2025}}
"""
    source.write_text(prefix + r"\entry{title={Second}}\end{document}")
    compile_case(source, work, env)
    with pdf.open(source.with_suffix(".pdf")) as doc:
        text = doc[0].get_text()
        for field in ("First", "Second", "Boston, MA", "Design", "2025"):
            assert text.count(field) == 1, text

    for fields in ("date={2026}", "title={}", "title={   }"):
        source.write_text(prefix + r"\entry{" + fields + r"}\end{document}")
        assert "Missing entry title" in compile_case(source, work, env, expected=1)


def check_centering(work, env):
    source = work / "profile-baselines.tex"
    rows = []
    for name, role, email in [("初夏", "设计师", "alpha"), ("Gregory", "Typography", "gyp")]:
        source.write_text(rf"""\documentclass{{ncv}}
\begin{{document}}
\begin{{profile}}\name{{{name}}}\role{{{role}}}\email{{{email}@example.com}}\end{{profile}}
\end{{document}}
""")
        compile_case(source, work, env)
        with pdf.open(source.with_suffix(".pdf")) as doc:
            rows.append(sorted({round(s["origin"][1], 2)
                                for b in doc[0].get_text("dict")["blocks"]
                                for line in b["lines"] for s in line["spans"]}))
    assert len(rows[0]) == 3 and rows[0] == rows[1], rows

    # Compare visible reference glyphs to the row centers, not to a saved
    # baseline. Vary the font, type size and grid without changing the offsets.
    source = work / "profile-centering.tex"
    template = r"""\documentclass{ncv}
\natexsetup{icons=false}
\newcommand{\sampleprofile}{%
  \begin{profile}
    \name{H}
    \role{H}
    \email{x}
    \phone{0}
    \\
    \link{https://x}
  \end{profile}}
\begin{document}
CONFIG
\sampleprofile
\end{document}
"""
    custom = r"""
\makeatletter
\setlength{\natex@gridunit}{5.5mm}
\let\originalprofilefont\ncv@profilefont
\renewcommand{\ncv@profilefont}[2]{%
  \originalprofilefont{\dimexpr#1*9/10\relax}{#2}}
\makeatother
\setmonofont{lmmonolt10-regular.otf}
"""
    for grid, config in [(6, ""), (5.5, custom)]:
        source.write_text(template.replace("CONFIG", config))
        compile_case(source, work, env)
        with pdf.open(source.with_suffix(".pdf")) as doc:
            page = doc[0]
            top = (page.rect.height - 43 * 6 * 72 / 25.4) / 2
            words = page.get_text("words")
            assert [w[4] for w in words] == ["H", "H", "x", "0", "x"]
            for word, row in zip(words, (.75, 2.25, 3.5, 3.5, 4.5)):
                center = top + row * grid * 72 / 25.4
                radius = grid * 72 / 25.4 * (.7 if row < 3 else .49)
                clip = pdf.Rect(word[0] - 1, center - radius, word[2] + 1, center + radius)
                pix = page.get_pixmap(matrix=pdf.Matrix(12, 12), colorspace=pdf.csGRAY, clip=clip)
                data = pix.samples
                ink = [i for i in range(pix.height)
                       if min(data[i*pix.stride:(i+1)*pix.stride]) < 180]
                actual = (pix.y + (ink[0] + ink[-1] + 1) / 2) / 12
                assert abs(actual - center) * 25.4 / 72 < .1, (word, grid, actual, center)


def check_urls(work, env):
    source = work / "urls.tex"
    source.write_text(r"""\documentclass{ncv}
\begin{document}
\begin{profile}
  \name{Alex}
  \link{https://example.org/my%20work?a_b=1&lang=en#top}
  \\
  \link{http://example.org/a\%20b?x=1\&y=2}
\end{profile}
\end{document}
""")
    compile_case(source, work, env)
    with pdf.open(source.with_suffix(".pdf")) as doc:
        assert doc[0].get_text().split() == [
            "Alex", "example.org/my%20work?a_b=1&lang=en#top", "example.org/a%20b?x=1&y=2"]


def check_skill_height(work, env):
    source = work / "skill-height.tex"
    section = r"\section{Skills}"
    entry = r"\entry{title={Tools}}"
    for heading, count, fits in [
        ("", 43, True), ("", 44, False), ("", 50, False),
        (section, 41, True), (section, 42, False),
        (section + entry, 39, True), (section + entry, 40, False),
    ]:
        items = ",".join([r"\makebox[100mm]{Test}"] * count)
        source.write_text(r"\documentclass{ncv}\begin{document}" + heading
                          + r"\cvitem{Group}{" + items + r"}\end{document}")
        if not fits:
            assert "CV item exceeds one page" in compile_case(source, work, env, expected=1)
        else:
            assert "Overfull" not in compile_case(source, work, env)
            run([*CHECK, source.with_suffix(".pdf")], work, env)
            with pdf.open(source.with_suffix(".pdf")) as doc:
                assert len(doc) == 1 and doc[0].get_text().count("Test") == count
