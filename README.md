<h1 align="center">natex</h1>

<p align="center">用于排版中英文文章、幻灯片和简历的极简 LaTeX 模板。</p>

<p align="center">
  <a href="https://namishu.com"><img src="https://img.shields.io/badge/Namishu-Typesetting-000000?style=flat" alt="Namishu 排版项目"></a>
  <a href="https://github.com/namishu/natex/releases/latest"><img src="https://img.shields.io/github/v/release/namishu/natex?label=Version&amp;color=E05D44&amp;style=flat" alt="最新正式版本"></a>
</p>

<p align="center"><strong>简体中文</strong> · <a href="README.en.md">English</a></p>

## 模板

| 名称 | 简介 | 示例 |
|---|---|---|
| `narticle` | A4 单栏文章，适合论文、讲义和技术文档 | [PDF](docs/narticle/narticle.pdf) · [TeX](docs/narticle/narticle.tex) |
| `nbeamer` | 16∶9 幻灯片，适合教学、演讲和学术报告 | [PDF](docs/nbeamer/nbeamer.pdf) · [TeX](docs/nbeamer/nbeamer.tex) |
| `ncv` | A4 单栏简历，按栏目列出教育背景、工作经历和项目经历 | [PDF](docs/ncv/ncv.pdf) · [TeX](docs/ncv/ncv.tex) · [照片](docs/ncv/chuxia.png) |

### 幻灯片扩展

| 名称 | 简介 | 示例 |
|---|---|---|
| `nbeamer-code` | 行内代码、代码块与自动换行 | [PDF](docs/nbeamer-code/nbeamer-code.pdf) · [TeX](docs/nbeamer-code/nbeamer-code.tex) |
| `nbeamer-images` | 多图排列与网格布局 | [PDF](docs/nbeamer-images/nbeamer-images.pdf) · [TeX](docs/nbeamer-images/nbeamer-images.tex) |

## 安装

需要 **TeX Live 2026** 和 **Python 3.11 或更高版本**。

1. [下载单文件安装器 `natex`](https://github.com/namishu/natex/releases/latest/download/natex)，无需解压。
2. 在包含 `natex` 文件的目录打开终端，运行对应的安装命令。

**macOS / Linux**

```sh
python3 natex install
```

**Windows · PowerShell**

```powershell
py -3 natex install
```

**从 v0.2.0 或更早版本升级**时，请下载新版安装器并按上面的步骤重新运行 `install`，无需先卸载。旧安装器的 `update` 无法处理新版安装包。

## 快速开始

任选一个示例，以 UTF-8 编码保存为 `main.tex`。在文件所在目录运行 `xelatex main.tex`，生成 `main.pdf`。

### 写文章

```latex
\documentclass{narticle}

\title{我的第一篇文章}
\author{张三}
\date{\today}

\begin{document}

\maketitle

\section{引言}

你好，世界！

\end{document}
```

### 做幻灯片

```latex
\documentclass{nbeamer}

\title{我的第一次演讲}
\author{张三}

\begin{document}

\begin{frame}
  \titlepage
\end{frame}

\begin{frame}{引言}
  你好，世界！
\end{frame}

\end{document}
```

### 写简历

```latex
\documentclass{ncv}

\begin{document}

\begin{profile}
  \name{张三}
  \email{zhangsan@example.com}
\end{profile}

\section{教育背景}
\entry{title={浙江大学}, subtitle={数学学士}, date={2020 -- 2024}}

\end{document}
```

## 常用命令

在安装器所在目录运行。Windows 用户将 `python3` 替换为 `py -3`。

| 操作 | 命令 |
|---|---|
| 安装 | `python3 natex install` |
| 查看安装器版本 | `python3 natex --version` |
| 查看已安装版本、状态和组件位置 | `python3 natex status` |
| 查看文件清单和 TeX 实际加载路径 | `python3 natex status --verbose` |
| 更新 | `python3 natex update` |
| 卸载 | `python3 natex uninstall` |

旧版安装记录中没有版本号时，`status` 会显示 `Unknown`。用新版安装器运行 `install` 即可安装并记录新版本。
