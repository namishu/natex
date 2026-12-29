\NeedsTeXFormat{LaTeX2e}[2025-06-01]
\ProvidesClass{ncv}[2026/12/29 v0.1.0 Grid-based bilingual CVs]
\input{natex-options.def}
\DeclareOption{language=zh}{\def\ncv@lang{zh-CN}}
\DeclareOption{language=en}{\def\ncv@lang{en}}
\ExecuteOptions{language=zh}
\ProcessOptions*\relax
\LoadClass[a4paper,11pt]{article}
\RequirePackage{iftex}
\RequireXeTeX
\RequirePackage{lmodern}
\RequirePackage{xeCJK}
\RequirePackage{graphicx,geometry}
\RequirePackage{xcolor}
\input{natex-grid.def}
\input{natex-print-fonts.def}
\RequirePackage{url}
\AddToHookNext{shipout/background}{\special{pdf:put @catalog << /Lang (\ncv@lang) >>}}
\input{natex-colors.def}
\DeclareRobustCommand{\alert}[1]{\textcolor{natexAlert}{\bfseries #1}}
\input{natex-icons.def}
\input{ncv-layout.def}
\input{ncv-style.def}
\endinput
