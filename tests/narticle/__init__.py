from support.checks import run_checks
from support.environment import run
from support.pdf import CHECK
from .test_overflow import check_overflow
from .test_components import check_footnotes, check_running_lines
from .test_language import check_article_language
from .test_layout import check_article, check_article_spacing


def run_suite(work, env, package):
    checks = (check_article, check_article_language, check_article_spacing,
              check_running_lines, check_footnotes, check_bounds, check_overflow)
    run_checks(__name__, checks, work, env)


def check_bounds(work, env):
    for path in sorted(work.glob("*.pdf")):
        run([*CHECK, path], work, env)
