import hashlib
import subprocess
from unittest.mock import patch

import pymupdf as pdf

from support.compile import compile_case
from support.environment import find_font


def check_sources(work, env):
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
    tree = work / "texmf"
    fonts = tree / "fonts/truetype/natex"
    # A TeX Live image may also ship WenKai in TEXMFLOCAL.
    env = dict(env, TTFONTS=str(fonts))
    for cls in ("narticle", "ncv", "nbeamer"):
        source = work / f"font-{cls}.tex"
        sample = r"中文 \textbf{粗体} \textsf{无衬线} \texttt{等宽}"
        if cls == "nbeamer":
            sample = r"\begin{frame}" + sample + r"\end{frame}"
        source.write_text(rf"\documentclass{{{cls}}}\begin{{document}}{sample}\end{{document}}")
        compile_case(source, work, env)
        with pdf.open(source.with_suffix(".pdf")) as doc:
            spans = [s for block in doc[0].get_text("dict")["blocks"]
                     for line in block.get("lines", []) for s in line["spans"]]
            for text, weight in [("中文", "Light"), ("粗体", "Medium"), ("无衬线", "Light"), ("等宽", "Light")]:
                assert any(text in s["text"] and "WenKai-" + weight in s["font"] for s in spans), spans

    for weight in ("Light", "Medium"):
        name = f"LXGWWenKai-{weight}.ttf"
        path = fonts / name
        hidden = work / "hidden.ttf"
        path.rename(hidden)
        try:
            for cls in ("narticle", "ncv", "nbeamer"):
                log = compile_case(work / f"font-{cls}.tex", work, env, expected=1)
                assert name in log and "Required font" in log, log[-1000:]
        finally:
            hidden.rename(path)
