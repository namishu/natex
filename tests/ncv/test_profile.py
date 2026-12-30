from pathlib import Path

import pymupdf as pdf

from support.compile import compile_case

CASES = Path(__file__).with_name("cases")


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
        with pdf.open((work / source.name).with_suffix(".pdf")) as doc:
            pix = doc[0].get_pixmap()
            colors = pix.color_count(colors=True)
            green = sum(n for (r, g, b), n in colors.items() if g > 220 and max(r, b) < 30)
            red = sum(n for (r, g, b), n in colors.items() if r > 220 and max(g, b) < 30)
            assert red < 50, (ext, red)
            area = 22.5 * 30 * (72 / 25.4) ** 2
            assert .85 * area < green < 1.05 * area, (ext, green)


def check_profile(work, env):
    source = CASES / "profiles.tex"
    compile_case(source, work, env)
    with pdf.open((work / source.name).with_suffix(".pdf")) as doc:
        assert doc[0].get_text().split() == [
            "Alex", "London", "alex@example.com", "example.com/alex"]

        with_icons = doc[0].search_for("alex@example.com")[0]

    source = work / source.name
    original = source.read_text().replace(r"\begin{document}", r"\begin{document}\natexsetup{icons=false}")
    source.write_text(original)
    compile_case(source, work, env)
    with pdf.open((work / source.name).with_suffix(".pdf")) as doc:
        words = doc[0].get_text("words")
        assert not doc[0].get_drawings()
        plain = doc[0].search_for("alex@example.com")[0]
        assert abs((with_icons.x0 - plain.x0) * 25.4 / 72 - 6) < .1
        assert abs(with_icons.y0 - plain.y0) < .1

    # Toggling boxes must not move text, even with a photo-free profile.
    source.write_text(original.replace(r"\begin{document}", r"\natexsetup{boxes=true}\begin{document}"))
    compile_case(source, work, env)
    with pdf.open((work / source.name).with_suffix(".pdf")) as doc:
        assert doc[0].get_text("words") == words
        edges = [d["rect"].y0 for d in doc[0].get_drawings()
                 if abs(d["rect"].width - 174 * 72 / 25.4) < 1 and d["rect"].height < .1]
        # Body frame, profile frame, name, location and one contact row.
        assert len(edges) == 10
        assert abs(edges[3] - edges[2] - 24 * 72 / 25.4) < .5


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
        with pdf.open((work / source.name).with_suffix(".pdf")) as doc:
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
        with pdf.open((work / source.name).with_suffix(".pdf")) as doc:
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
