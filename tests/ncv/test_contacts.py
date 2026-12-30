from pathlib import Path

import pymupdf as pdf

from support.compile import compile_case

CASES = Path(__file__).with_name("cases")


def check_contacts(work, env):
    source = CASES / "contacts.tex"
    compile_case(source, work, env)
    with pdf.open((work / source.name).with_suffix(".pdf")) as doc:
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
        with pdf.open((work / source.name).with_suffix(".pdf")) as doc:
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
        with pdf.open((work / source.name).with_suffix(".pdf")) as doc:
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


def check_urls(work, env):
    source = CASES / "urls.tex"
    compile_case(source, work, env)
    with pdf.open((work / source.name).with_suffix(".pdf")) as doc:
        assert doc[0].get_text().split() == [
            "Alex", "example.org/my%20work?a_b=1&lang=en#top", "example.org/a%20b?x=1&y=2"]
