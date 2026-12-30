import shutil
from pathlib import Path

from support.checks import run_checks
from support.compile import compile_case
from support.environment import ROOT, run
from support.pdf import CHECK, test_asset
from .test_code import check_code
from .test_images import check_image_grids, check_image_heights
from .test_layout import (check_boundaries, check_container_exits, check_container_heights,
                          check_geometry, check_layout, check_margins, check_rhythm, check_wrappers)
from .test_navigation import check_navigation_width, check_pages, check_truncation
from .test_overflow import check_overflow
from .test_spacing import check_body_spacing, check_spacing_rules


def run_suite(work, env, package, group=None):
    test_asset(work / "wide.png", 120, 30)
    test_asset(work / "tall.png", 30, 120)
    run_checks(__name__, GROUPS, work, env, group=group)


def check_code_layout(work, env):
    check_layout(work, env, code=True)


def check_example(work, env):
    shutil.copytree(ROOT / "docs/nbeamer/figures", work / "figures")
    compile_case(ROOT / "docs/nbeamer/nbeamer.tex", work, env, passes=2)
    run([*CHECK, "nbeamer.pdf"], work, env)


def check_column_widths(work, env):
    compile_case(Path(__file__).parent / "cases/column-widths.tex", work, env)


GROUPS = {
    "layout": (check_container_exits, check_container_heights, check_layout, check_image_grids,
               check_overflow, check_example, check_pages, check_navigation_width,
               check_geometry, check_column_widths, check_margins),
    "content": (check_wrappers, check_spacing_rules, check_body_spacing, check_truncation,
                check_image_heights, check_code, check_code_layout, check_rhythm, check_boundaries),
}
