import sys

import pymupdf as pdf

from support.environment import ROOT

BOUNDS = [sys.executable, str(ROOT / "tools/check_bounds.py")]
CHECK = [*BOUNDS, "--strict"]


def test_asset(path, width, height):
    with pdf.open() as doc:
        page = doc.new_page(width=width, height=height)
        page.draw_rect(page.rect, color=(0, 0, 0), fill=(.7, .7, .7), width=3)
        page.draw_line((0, 0), (width, height), width=2)
        page.draw_circle((width / 2, height / 2), 5, fill=(1, 1, 1))
        page.get_pixmap().save(path)
