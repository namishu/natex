\NeedsTeXFormat{LaTeX2e}[2020-10-01]
\ProvidesClass{narticle}[2026/12/28 Grid-based bilingual articles]
\input{natex-options.def}
\DeclareOption*{\ClassError{narticle}{Unsupported class option '\CurrentOption'}{Choose fontset=auto, fandol, or custom.}}
\ProcessOptions\relax
\LoadClass[a4paper,11pt]{article}
\RequirePackage{iftex}
\RequireXeTeX
\RequirePackage{lmodern}
\RequirePackage{xeCJK}
\RequirePackage{amsmath}
\RequirePackage{graphicx}
\RequirePackage{booktabs}
\RequirePackage{geometry}
\RequirePackage{xcolor}
\input{natex-grid.def}
\input{natex-fonts.def}
\newcommand{\natex@wenkai}[1]{%
  \setCJKmainfont{LXGWWenKai-Light.ttf}[#1BoldFont=LXGWWenKai-Medium.ttf,AutoFakeSlant=.18]%
  \xeCJKsetup{AutoFallBack=true}%
  \setCJKfallbackfamilyfont{\CJKrmdefault}[BoldFont=FandolSong-Bold.otf]{FandolSong-Regular.otf}}
\newcommand{\natex@fontset@fandol}{%
  \setCJKmainfont{FandolSong-Regular.otf}[BoldFont=FandolSong-Bold.otf,ItalicFont=FandolKai-Regular.otf]}
\newcommand{\natex@fontset@custom}{}
\def\narticle@custom{custom}
\ifx\natex@fontset\narticle@custom\else
  \setCJKsansfont{FandolHei-Regular.otf}[BoldFont=FandolHei-Bold.otf]
  \setCJKmonofont{FandolFang-Regular.otf}
\fi
\csname natex@fontset@\natex@fontset\endcsname
\input{narticle-layout.def}
\input{narticle-style.def}
\RequirePackage[hidelinks]{hyperref}
\endinput
