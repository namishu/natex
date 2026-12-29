import re

from support.environment import ROOT
from .test_fonts import check_fonts


def run_suite(work, env, package):
    for path in (ROOT / "tex").glob("*/*.cls"):
        prefix = re.escape(r"\ProvidesClass{" + path.stem + "}[")
        version = r"\d{4}/\d{2}/\d{2} v\d+\.\d+\.\d+ "
        assert re.search(prefix + version, path.read_text()), f"Missing class version in {path}"
    check_fonts(work, env)
