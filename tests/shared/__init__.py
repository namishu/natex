from .test_fonts import check_fonts


def run_suite(work, env, package):
    check_fonts(work, env)
