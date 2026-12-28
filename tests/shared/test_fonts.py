import hashlib
from pathlib import Path
import shutil
import subprocess
import tomllib
from unittest.mock import patch

import pymupdf as pdf

from support.compile import compile_case
from support.environment import ROOT


def find_font(name, checksum, cache):
    path = cache / name
    if not path.is_file():
        result = subprocess.run(["kpsewhich", name], text=True, capture_output=True)
        if result.returncode or not result.stdout.strip():
            raise FileNotFoundError(f"Missing {name}. Install natex with fonts or populate {cache}.")
        path = Path(result.stdout.strip()).resolve()
    with path.open("rb") as fp:
        if hashlib.file_digest(fp, "sha256").hexdigest() != checksum:
            raise ValueError(f"Font checksum mismatch: {path}")
    return path


def check_sources(work):
    # Simulate an offline machine, then a corrupt cache and a valid TeX lookup.
    name = "fixture.ttf"
    expected = hashlib.sha256(b"fixture").hexdigest()
    cache = work / "cache"
    cache.mkdir()
    with patch("subprocess.run", return_value=subprocess.CompletedProcess([], 1, "")):
        try:
            find_font(name, expected, cache)
        except FileNotFoundError as error:
            assert name in str(error)
        else:
            raise AssertionError("Missing font accepted")
    cached = cache / name
    cached.write_bytes(b"invalid")
    try:
        find_font(name, expected, cache)
    except ValueError as error:
        assert "checksum" in str(error)
    else:
        raise AssertionError("Corrupt font accepted")
    cached.write_bytes(b"fixture")
    assert find_font(name, expected, cache) == cached
    with patch("subprocess.run", return_value=subprocess.CompletedProcess([], 0, str(cached))):
        assert find_font(name, expected, work) == cached


def check_fonts(work, env):
    check_sources(work)
    manifest = work / "texmf/doc/latex/natex/font-sources.toml"
    files = tomllib.loads(manifest.read_text())["wenkai"]["files"]
    paths = [find_font(name, checksum, ROOT / ".cache/fonts") for name, checksum in files.items()]
    tree = work / "texmf"
    local_fonts = work / "fonts"
    local_fonts.mkdir()
    shutil.copy(paths[0], local_fonts)
    sample = r"""\documentclass{nbeamer}
\begin{document}
\begin{frame}
字体
\end{frame}
\end{document}
"""

    def check_font(expected, text):
        source = work / f"font-{expected}.tex"
        source.write_text(text)
        compile_case(source, work, env, passes=1)
        with pdf.open(source.with_suffix(".pdf")) as doc:
            spans = [s for block in doc[0].get_text("dict")["blocks"]
                     for line in block["lines"] for s in line["spans"] if "字体" in s["text"]]
            span, = spans
            assert expected in span["font"], (expected, span)

    check_font("FandolHei", sample)
    installed = tree / "fonts/truetype/natex"
    installed.mkdir(parents=True)
    for path in paths:
        shutil.copy(path, installed)
    shutil.rmtree(local_fonts)
    check_font("WenKai", sample)
    custom = sample.replace("{nbeamer}", "[fontset=custom]{nbeamer}\n"
                            r"\setCJKsansfont{FandolSong-Regular.otf}")
    check_font("FandolSong", custom)
    # Keep the PDFs and logs without retaining 52 MB of font copies per run.
    for path in paths:
        (installed / path.name).unlink()
