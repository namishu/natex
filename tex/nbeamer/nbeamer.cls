\NeedsTeXFormat{LaTeX2e}
\ProvidesClass{nbeamer}[2026/11/25 v0.1.0 Grid-based bilingual slides]
\def\nbeamer@checkmode{warn}
\DeclareOption{check=off}{\def\nbeamer@checkmode{off}}
\DeclareOption{check=warn}{\def\nbeamer@checkmode{warn}}
\DeclareOption{check=strict}{\def\nbeamer@checkmode{strict}}
\DeclareOption*{\ClassError{nbeamer}{Unsupported class option '\CurrentOption'}{Remove the unsupported option.}}
\ProcessOptions\relax
\LoadClass[aspectratio=169,t,onlytextwidth]{beamer}
\RequirePackage{iftex}
\RequireXeTeX
\RequirePackage{xeCJK}
\RequirePackage{xeCJKfntef}
\RequirePackage{tikz}
\RequirePackage{booktabs}
\RequirePackage{ragged2e}
\input{natex-fonts.def}
\setsansfont{LXGWWenKai-Light.ttf}[BoldFont=LXGWWenKai-Medium.ttf,AutoFakeSlant=.18]
\input{natex-grid.def}

\input{nbeamer-layout.def}
\input{nbeamer-spacing.def}
\input{nbeamer-checks.def}
\input{nbeamer-style.def}
\input{nbeamer-pages.def}
\input{nbeamer-compat.def}
\endinput
