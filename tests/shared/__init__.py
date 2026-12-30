import re

from support.checks import run_checks
from support.environment import ROOT
from .test_fonts import check_fonts, check_sources


def run_suite(work, env, package):
    run_checks(__name__, (check_versions, check_sources, check_fonts), work, env)


def check_versions(work, env):
    for path in (ROOT / "tex").glob("*/*.cls"):
        prefix = re.escape(r"\ProvidesClass{" + path.stem + "}[")
        version = r"\d{4}/\d{2}/\d{2} v\d+\.\d+\.\d+ "
        assert re.search(prefix + version, path.read_text()), f"Missing class version in {path}"
