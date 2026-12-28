from support.environment import run
from support.pdf import CHECK
from .test_overflow import check_overflow
from .test_components import check_footnotes, check_running_lines
from .test_language import check_article_language
from .test_layout import check_article, check_article_spacing


def run_suite(work, env, package):
    check_article(work, env)
    check_article_language(work, env)
    check_article_spacing(work, env)
    check_running_lines(work, env)
    check_footnotes(work, env)
    for path in sorted(work.glob("*.pdf")):
        run([*CHECK, path], work, env)
    check_overflow(work, env)
