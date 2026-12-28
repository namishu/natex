<h1 align="center">natex</h1>

<p align="center">Minimalist LaTeX templates for writing and presenting in Chinese and English.</p>

<p align="center">
  <a href="https://namishu.com"><img src="https://img.shields.io/badge/Namishu-Typesetting-000000?style=flat" alt="Namishu Typesetting"></a>
  <a href="https://github.com/namishu/natex/releases/latest"><img src="https://img.shields.io/github/v/release/namishu/natex?label=Version&amp;color=E05D44&amp;style=flat" alt="Latest release"></a>
  <a href="#install"><img src="https://img.shields.io/badge/LaTeX-TeX_Live_2026-3776AB?style=flat" alt="LaTeX · TeX Live 2026"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/License-MIT-22A06B?style=flat" alt="MIT License"></a>
</p>

<p align="center"><strong>English</strong> · <a href="README.zh-CN.md">简体中文</a></p>

<p align="center">
  <a href="#documentation">Documentation</a> · <a href="#install">Install</a> ·
  <a href="#locate-installed-files">Locate files</a> · <a href="#uninstall">Uninstall</a>
</p>

---

## Documentation

| Class | Format | Guide and example |
|---|---|---|
| `narticle` | Single-column A4 articles | [PDF](docs/narticle/narticle.pdf) · [Source](docs/narticle/narticle.tex) |
| `nbeamer` | 16:9 slides | [PDF](docs/nbeamer/nbeamer.pdf) · [Source](docs/nbeamer/nbeamer.tex) |

For slides, see [Code listings](docs/nbeamer-code/nbeamer-code.pdf), [Image grids](docs/nbeamer-images/nbeamer-images.pdf) and [Layout design](docs/design/design.pdf).

## Install

Install with **Python 3.11 or later** and compile with **XeLaTeX**. One installation includes both classes, both slide extensions and the Light and Medium weights of LXGW WenKai.

**Moving from standalone nbeamer** — Run `python3 nbeamer uninstall` with the old installer first. Keep `\documentclass{nbeamer}` and replace `\nbsetup` and `\nbgrid` with `\natexsetup` and `\natexgrid` respectively. Replace `\nbemph` with `\nemph` and `\nbmute` with `\nmute`. The old commands have been removed.

Download the `natex` installer from [GitHub Releases](https://github.com/namishu/natex/releases). If only standalone nbeamer releases are available, run `./dev package --repo namishu/natex` at the repository root to build the installer in `.build/dist/`. From the installer directory, run the command for your platform.

| Platform | Command |
|---|---|
| macOS or Linux | `python3 natex install` |
| Windows (PowerShell) | `py -3 natex install` |

The installer checks the [TeX Live dependencies](texlive-requirements.txt) and installs missing packages from your configured repository. If this fails, installation stops. It also checks WenKai against the version specified by the release. If the fonts cannot be installed, the template remains available with Fandol. The installer prints the installed paths.

Use `--no-fonts` to skip WenKai. If your system package manager supplies the TeX dependencies, use `--no-deps`. On Windows, replace `python3` below with `py -3`.

**Offline installation.** Download the installer and run this command in its folder:

```sh
python3 natex install --no-deps --no-fonts
```

## Compile documents

Install PyMuPDF or uv for the repository’s PDF checks. Run these commands at the repository root to build each guide alongside its source.

```sh
latexmk -xelatex docs/narticle/narticle.tex
latexmk -xelatex docs/nbeamer/nbeamer.tex
```

For your own document, run `latexmk -xelatex main.tex` in the folder containing your source. To preview changes as you save, use `latexmk -xelatex -pvc main.tex`.

## Locate installed files

These commands work across TeX Live platforms. The first prints your personal TeX root. The others print the full paths of the classes and optional WenKai font that TeX finds. Run them from your document folder to see which copy it will use.

```sh
kpsewhich -var-value=TEXMFHOME
kpsewhich narticle.cls
kpsewhich nbeamer.cls
kpsewhich LXGWWenKai-Light.ttf
```

Under the installation root, `tex/latex/natex/` holds the classes and extensions, `fonts/truetype/natex/` holds the optional fonts, and `doc/latex/natex/` holds the README, font manifest, and font license.

## Update

Run these commands from the folder containing the installer.

| Goal | Command |
|---|---|
| Update the template and extensions; keep installed fonts | `python3 natex update` |
| Also check the fonts and download them if needed | `python3 natex update --fonts` |
| Install a specific release (replace `vX.Y.Z` with its tag) | `python3 natex install --version vX.Y.Z` |

## Uninstall

```sh
python3 natex uninstall
```

This removes natex's classes, extensions, documentation, and WenKai fonts from the personal TeX tree. Your source files and PDFs stay in their folders. Shared TeX Live packages stay installed. If you installed with `--texmfhome DIR`, supply the same option when updating or uninstalling. You can then delete the downloaded installer and archives.
