<h1 align="center">natex</h1>

<p align="center">Minimalist LaTeX templates for articles, slides and résumés in Chinese and English.</p>

<p align="center">
  <a href="https://namishu.com"><img src="https://img.shields.io/badge/Namishu-Typesetting-000000?style=flat" alt="Namishu Typesetting"></a>
  <a href="https://github.com/namishu/natex/releases/latest"><img src="https://img.shields.io/github/v/release/namishu/natex?label=Version&amp;color=E05D44&amp;style=flat" alt="Latest release"></a>
</p>

<p align="center"><a href="README.md">简体中文</a> · <strong>English</strong></p>

## Templates

| Name | Description | Examples |
|---|---|---|
| `narticle` | Single-column A4 layout for papers, handouts and technical documents | [PDF](docs/narticle/narticle.pdf) · [TeX](docs/narticle/narticle.tex) |
| `nbeamer` | 16:9 slides for lectures, talks and research presentations | [PDF](docs/nbeamer/nbeamer.pdf) · [TeX](docs/nbeamer/nbeamer.tex) |
| `ncv` | Single-column A4 résumé with sections for education, work experience and projects | [PDF](docs/ncv/ncv.pdf) · [TeX](docs/ncv/ncv.tex) · [Photo](docs/ncv/chuxia.png) |

### Slide extensions

| Name | Description | Examples |
|---|---|---|
| `nbeamer-code` | Inline code and code blocks with automatic line wrapping | [PDF](docs/nbeamer-code/nbeamer-code.pdf) · [TeX](docs/nbeamer-code/nbeamer-code.tex) |
| `nbeamer-images` | Arrange multiple images in a grid | [PDF](docs/nbeamer-images/nbeamer-images.pdf) · [TeX](docs/nbeamer-images/nbeamer-images.tex) |

## Install

You’ll need **TeX Live 2026** and **Python 3.11 or later**.

1. [Download the single-file `natex` installer](https://github.com/namishu/natex/releases/latest/download/natex). No extraction is needed.
2. Open a terminal in the folder containing the `natex` file and run the command for your platform.

**macOS / Linux**

```sh
python3 natex install
```

**Windows · PowerShell**

```powershell
py -3 natex install
```

**Upgrading from v0.2.0 or earlier?** Download the new installer and run `install` as shown above. You don’t need to uninstall the previous version first. The old installer’s `update` command cannot read the new package format.

## Quick start

Save any example below as `main.tex` in UTF-8. Run `xelatex main.tex` in the same folder to generate `main.pdf`.

### Write an article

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
| Show the installer version | `python3 natex --version` |
| Show the installed version, status and component locations | `python3 natex status` |
| List files and TeX lookup paths | `python3 natex status --verbose` |
| Update | `python3 natex update` |
| Uninstall | `python3 natex uninstall` |

If an older installation has no version record, `status` displays `Unknown`. Run `install` with the new installer to install and record the new version.
