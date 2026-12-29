<h1 align="center">natex</h1>

<p align="center">Minimalist LaTeX templates for articles, slides and résumés in Chinese and English.</p>

<p align="center">
  <a href="https://namishu.com"><img src="https://img.shields.io/badge/Namishu-Typesetting-000000?style=flat" alt="Namishu Typesetting"></a>
  <a href="https://github.com/namishu/natex/releases/latest"><img src="https://img.shields.io/github/v/release/namishu/natex?label=Version&amp;color=E05D44&amp;style=flat" alt="Latest release"></a>
  <a href="#install"><img src="https://img.shields.io/badge/LaTeX-TeX_Live_2026-3776AB?style=flat" alt="LaTeX · TeX Live 2026"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/License-MIT-22A06B?style=flat" alt="MIT License"></a>
</p>

<p align="center"><a href="README.md">简体中文</a> · <strong>English</strong></p>

## Templates

natex is a collection of three LaTeX templates for articles, slides and résumés. Each template sets the page size, fonts and layout and supports Chinese and English in the same document. Select a template on the first line, for example `\documentclass{narticle}`, and compile with XeLaTeX.

Open a PDF to preview the layout or download the TeX source to adapt it. To compile the full résumé example, save the photo in the same folder as the source file.

| Name | Description | Examples |
|---|---|---|
| `narticle` | Single-column A4 layout for papers, handouts and technical documents | [PDF](docs/narticle/narticle.pdf) · [TeX](docs/narticle/narticle.tex) |
| `nbeamer` | 16:9 slides for lectures, talks and research presentations | [PDF](docs/nbeamer/nbeamer.pdf) · [TeX](docs/nbeamer/nbeamer.tex) |
| `ncv` | Single-column A4 résumé for education, work experience and projects, with an optional photo | [PDF](docs/ncv/ncv.pdf) · [TeX](docs/ncv/ncv.tex) · [Photo](docs/ncv/chuxia.png) |

### Slide extensions

Add `\usepackage{nbeamer-code}` or `\usepackage{nbeamer-images}` after `\documentclass{nbeamer}`. Both extensions can be used together.

| Name | Description | Examples |
|---|---|---|
| `nbeamer-code` | Inline code and code blocks with automatic line wrapping | [PDF](docs/nbeamer-code/nbeamer-code.pdf) · [TeX](docs/nbeamer-code/nbeamer-code.tex) |
| `nbeamer-images` | Arrange images in rows and columns | [PDF](docs/nbeamer-images/nbeamer-images.pdf) · [TeX](docs/nbeamer-images/nbeamer-images.tex) |

## Install

You’ll need **TeX Live 2026** and **Python 3.11 or later**.

1. Download the `natex` installer from [GitHub Releases](https://github.com/namishu/natex/releases).
2. Open a terminal in the download folder and run the command for your platform.

**macOS / Linux**

```sh
python3 natex install
```

**Windows · PowerShell**

```powershell
py -3 natex install
```

One installation includes all three templates and both extensions. The installer adds any missing TeX packages and downloads LXGW WenKai.

When upgrading from an older release, download the new installer and run `install` with it. Running `update` with the old installer uses its original file handling rules. If the new installer reports a template filename conflict, move your own file outside the installation directory and retry.

Uninstall removes only fonts that the installer recorded and that remain unchanged. It preserves personal fonts and fonts from older installations without ownership records.

## Quick start

Save any example below as `main.tex` in UTF-8. Run `xelatex main.tex` in the same folder to generate `main.pdf`.

### Write an article

Use `\maketitle` to display the title, author and date. Start each section with `\section`.

```latex
\documentclass[language=en]{narticle}

\title{My First Article}
\author{Alex Chen}
\date{\today}

\begin{document}

\maketitle

\section{Introduction}

Hello, world!

\end{document}
```

### Create slides

Use one `frame` per slide. This example creates a title slide and a content slide.

```latex
\documentclass{nbeamer}

\title{My First Talk}
\author{Alex Chen}

\begin{document}

\begin{frame}
  \titlepage
\end{frame}

\begin{frame}{Introduction}
  Hello, world!
\end{frame}

\end{document}
```

### Write a résumé

Use `profile` for contact details, `\section` for headings and `\entry` for each qualification or position.

```latex
\documentclass[language=en]{ncv}

\begin{document}

\begin{profile}
  \name{Alex Chen}
  \email{alex@example.com}
\end{profile}

\section{Education}
\entry{title={Zhejiang University}, subtitle={BSc in Mathematics}, date={2020 -- 2024}}

\end{document}
```

## Commands

Run these commands in the installer folder. On Windows, replace `python3` with `py -3`.

| Task | Command |
|---|---|
| Install | `python3 natex install` |
| Check installation status and file locations | `python3 natex status` |
| Update | `python3 natex update` |
| Uninstall | `python3 natex uninstall` |

## Development commands

Run these commands from the repository root.

| Task | Command |
|---|---|
| Run all tests (up to three suites in parallel) | `./dev test` |
| Run all tests sequentially | `./dev test --jobs 1` |
| Run one suite | `./dev test ncv` |
| Build and check all documents | `./dev docs` |
| Build and check one document | `./dev docs narticle` |
| Check slides for overflowing body content | `./dev check docs/nbeamer/nbeamer.pdf` |
| Build the installer | `./dev package --repo namishu/natex` |

To build a different document, replace `narticle` with `ncv`, `nbeamer`, `nbeamer-code`, `nbeamer-images` or `design`. The PDFs are in `.build/docs/` and the installer is at `.build/dist/natex`.

## License

[MIT License](LICENSE)
