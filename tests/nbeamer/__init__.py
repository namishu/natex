import shutil
from pathlib import Path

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


def run_suite(work, env, package):
    test_asset(work / "wide.png", 120, 30)
    test_asset(work / "tall.png", 30, 120)
    check_wrappers(work, env)
    check_spacing_rules(work, env)
    check_body_spacing(work, env)
    check_truncation(work, env)
    check_image_heights(work, env)
    check_code(work, env)
    check_layout(work, env, code=True)
    check_rhythm(work, env)
    check_boundaries(work, env)
    check_container_exits(work, env)
    check_container_heights(work, env)
    check_layout(work, env)
    check_image_grids(work, env)
    check_overflow(work, env)
    shutil.copytree(ROOT / "docs/nbeamer/figures", work / "figures")
    core_example = ROOT / "docs/nbeamer/nbeamer.tex"
    compile_case(core_example, work, env, passes=2)
    run([*CHECK, "nbeamer.pdf"], work, env)
    check_pages(work, env)
    check_navigation_width(work, env)
    check_geometry(work, env)
    compile_case(Path(__file__).parent / "cases/column-widths.tex", work, env)
    check_margins(work, env)
