<h1 align="center">natex</h1>

<p align="center">面向中英文写作与演讲的极简 LaTeX 模板。</p>

<p align="center">
  <a href="https://namishu.com"><img src="https://img.shields.io/badge/Namishu-Typesetting-000000?style=flat" alt="Namishu 排版项目"></a>
  <a href="https://github.com/namishu/natex/releases/latest"><img src="https://img.shields.io/github/v/release/namishu/natex?label=Version&amp;color=E05D44&amp;style=flat" alt="最新正式版本"></a>
  <a href="#安装"><img src="https://img.shields.io/badge/LaTeX-TeX_Live_2026-3776AB?style=flat" alt="LaTeX · TeX Live 2026"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/License-MIT-22A06B?style=flat" alt="MIT 许可证"></a>
</p>

<p align="center"><a href="README.md">English</a> · <strong>简体中文</strong></p>

<p align="center">
  <a href="#文档">文档</a> · <a href="#安装">安装</a> ·
  <a href="#查询安装位置">查询安装位置</a> · <a href="#卸载">卸载</a>
</p>

---

## 文档

| 文档类 | 用途 | 手册与示例 |
|---|---|---|
| `narticle` | A4 单栏文章 | [使用手册](docs/narticle/narticle.pdf) · [源文件](docs/narticle/narticle.tex) |
| `nbeamer` | 16∶9 幻灯片 | [使用手册](docs/nbeamer/nbeamer.pdf) · [源文件](docs/nbeamer/nbeamer.tex) |

幻灯片扩展与设计说明见[代码排版](docs/nbeamer-code/nbeamer-code.pdf)、[图片网格](docs/nbeamer-images/nbeamer-images.pdf)和[版面设计](docs/design/design.pdf)。

## 安装

使用 **Python 3.11 或更高版本** 安装，用 **XeLaTeX** 编译。一次安装包含两种文档类、两个幻灯片扩展以及共用的霞鹜文楷 Light 和 Medium 字体。

**从独立版 nbeamer 迁移**　先使用原安装器运行 `python3 nbeamer uninstall`。保留文稿中的 `\documentclass{nbeamer}`，把 `\nbsetup` 和 `\nbgrid` 分别替换为 `\natexsetup` 和 `\natexgrid`。将 `\nbemph` 和 `\nbmute` 分别改为 `\nemph` 和 `\nmute`。旧命令已移除。

从 [GitHub Releases](https://github.com/namishu/natex/releases) 下载名为 `natex` 的安装器。若只有旧版 nbeamer 发布包，可在本仓库根目录运行 `./dev package --repo namishu/natex`，从 `.build/dist/` 取得安装器。在安装器所在目录运行以下命令。

| 平台 | 安装命令 |
|---|---|
| macOS 或 Linux | `python3 natex install` |
| Windows（PowerShell） | `py -3 natex install` |

安装器先检查 [TeX Live 依赖](texlive-requirements.txt)，从当前配置的仓库补齐缺少的包；依赖失败时停止安装。霞鹜文楷按所选发布版指定的版本校验，字体安装失败时会给出警告，模板仍可使用 Fandol。完成后会显示实际安装路径。

只用 TeX 自带字体时加 `--no-fonts`。如果已用系统包管理器配好 TeX 依赖，可加 `--no-deps`。Windows 用户可将下文的 `python3` 换成 `py -3`。

**离线安装。** 下载安装器，在所在目录运行以下命令即可安装模板和扩展。

```sh
python3 natex install --no-deps --no-fonts
```

## 编译文档

仓库内的 PDF 检查需要 PyMuPDF 或 uv。在仓库根目录运行以下命令编译两份手册。PDF 与源文件在同一目录。

```sh
latexmk -xelatex docs/narticle/narticle.tex
latexmk -xelatex docs/nbeamer/nbeamer.tex
```

编译自己的文稿时，进入主文件所在目录，运行 `latexmk -xelatex main.tex`。如果希望保存后自动重新编译并预览，使用 `latexmk -xelatex -pvc main.tex`。

## 查询安装位置

以下命令适用于各平台的 TeX Live。第一条显示个人 TeX 根目录，其余命令分别查询模板和可选的霞鹜文楷字体。在文稿目录中执行，就能看到这份文稿实际使用的文件路径。

```sh
kpsewhich -var-value=TEXMFHOME
kpsewhich narticle.cls
kpsewhich nbeamer.cls
kpsewhich LXGWWenKai-Light.ttf
```

安装根目录下，`tex/latex/natex/` 存放核心模板和扩展，`fonts/truetype/natex/` 存放可选字体，`doc/latex/natex/` 存放使用说明、字体清单和字体许可证。

## 更新

在安装器所在目录执行对应命令。

| 用途 | 命令 |
|---|---|
| 更新模板和扩展，保留已安装的字体 | `python3 natex update` |
| 同时检查字体，按需下载 | `python3 natex update --fonts` |
| 安装指定版本（将 `vX.Y.Z` 换成发布标签） | `python3 natex install --version vX.Y.Z` |

## 卸载

```sh
python3 natex uninstall
```

这会移除个人 TeX 目录中的 natex 模板、扩展、说明文件和霞鹜文楷。你的文稿和 PDF 会留在原处。共享的 TeX Live 宏包会保留。如果安装时指定过 `--texmfhome DIR`，更新和卸载时也传入相同路径。卸载后可以直接删除下载的安装器和压缩包。
