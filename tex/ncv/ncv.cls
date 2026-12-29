\NeedsTeXFormat{LaTeX2e}[2025-06-01]
\ProvidesClass{ncv}[2026/12/29 v0.1.0 Grid-based bilingual CVs]
\DeclareOption{language=zh}{\def\ncv@lang{zh-CN}}
\DeclareOption{language=en}{\def\ncv@lang{en}}
\ExecuteOptions{language=zh}
\DeclareOption*{\ClassError{ncv}{Unsupported class option '\CurrentOption'}{Use language=zh or language=en.}}
\ProcessOptions*\relax
\LoadClass[a4paper,11pt]{article}
\RequirePackage{iftex}
\RequireXeTeX
\RequirePackage{lmodern}
\RequirePackage{xeCJK}
\RequirePackage{graphicx,geometry}
\RequirePackage{xcolor}
\input{natex-grid.def}
\input{natex-fonts.def}
\RequirePackage{url}
\AddToHookNext{shipout/background}{\special{pdf:put @catalog << /Lang (\ncv@lang) >>}}
\input{natex-colors.def}
\DeclareRobustCommand{\alert}[1]{\textcolor{natexAlert}{\bfseries #1}}
\input{natex-icons.def}
\input{ncv-layout.def}
\input{ncv-style.def}
\endinput
