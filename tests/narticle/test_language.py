import pymupdf as pdf

from support.compile import compile_case


def check_article_language(work, env):
    for option, labels in [
        ("", ("摘要", "图1", "表1", "目录", "参考文献")),
        (",language=zh", ("摘要", "图1", "表1", "目录", "参考文献")),
        (",language=en", ("Abstract", "Figure1", "Table1", "Contents", "References")),
    ]:
        source = work / f"language-{option[-2:] or 'default'}.tex"
        source.write_text(r"\documentclass[fontset=fandol" + option + r"""]{narticle}
\renewcommand{\indexname}{Custom}
\title{Title}
\author{Author\thanks{Author note} \and Coauthor\\Collaborator}
\institute{Institute}
\date{2026-12-28}
\begin{document}
\maketitle
\begin{abstract}
A square grows by one row and one column. Counting the new cells in two ways
explains why the sum of the first few odd numbers is a square.
\end{abstract}
\section{Test}\label{sec:test}
\begin{figure}[h]\caption{A}\label{fig:a}\end{figure}
\begin{table}[h]\caption{B}\label{tab:b}\end{table}
\begin{equation}a=b\label{eq:c}\end{equation}
\autoref{fig:a}, \autoref{tab:b}, \autoref{eq:c}, \autoref{sec:test}\par
\contentsname\quad\refname\quad\indexname
\end{document}
""")
        compile_case(source, work, env, passes=2)
        with pdf.open(source.with_suffix(".pdf")) as doc:
            text = "".join("".join(page.get_text().split()) for page in doc)
            refs = "Figure1,Table1,Equation1,section1" if option == ",language=en" else "图1,表1,公式1,章节1"
            assert all(label in text for label in (*labels, "Custom", refs)), (option, text)
            assert labels[1] + ".A" in text and labels[2] + ".B" in text
            assert "Coauthor" in text and "Authornote" in text
            # Without explicit emphasis commands, all article text stays black.
            assert all(span["color"] == 0 for page in doc for block in page.get_text("dict")["blocks"]
                       for line in block.get("lines", []) for span in line["spans"])
            fields = [doc[0].search_for(value)[0] for value in ("Institute", "2026-12-28")]
            origins = {span["text"]: span["origin"][1] for block in doc[0].get_text("dict")["blocks"]
                       for line in block.get("lines", []) for span in line["spans"]}
            for upper, lower, mm in (("Title", "Coauthor", 12), ("Coauthor", "Collaborator", 6),
                                     ("Collaborator", "Institute", 6),
                                     ("Institute", "2026-12-28", 6)):
                assert abs(origins[lower] - origins[upper] - mm * 72 / 25.4) < .1
            assert all(abs(box.x0 + box.x1 - doc[0].rect.width) < 1 for box in fields)
            heading, = doc[0].search_for(labels[0])
            assert abs(heading.x0 + heading.x1 - doc[0].rect.width) < 1
            section, = doc[0].search_for("Test")
            lines = [pdf.Rect(line["bbox"]) for block in doc[0].get_text("dict")["blocks"]
                     for line in block.get("lines", []) if heading.y1 < line["bbox"][1] < section.y0]
            assert len(lines) >= 2
            assert abs(lines[1].y0 - lines[0].y0 - 4.5 * 72 / 25.4) < .1
            assert all(abs(line.x0 - 36 * 72 / 25.4) < .5 for line in lines)
            assert all(abs(line.x1 - 174 * 72 / 25.4) < .5 for line in lines[:-1])
            assert lines[-1].x1 < lines[0].x1
            assert len(doc[0].get_links()) >= 4
