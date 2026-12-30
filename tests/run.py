"""Run independent natex suites against one installer."""
import argparse
from concurrent.futures import ProcessPoolExecutor, as_completed
import importlib
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time
import traceback

from support.environment import ROOT, copy_installation, environment, install

SUITES = ("nbeamer", "ncv", "narticle", "installer", "shared")
DEFAULT_JOBS = min(5, os.cpu_count() or 1)


def run_suite(name, output, package, source, group=None):
    label = name if group is None else f"{name}/{group}"
    work = output / label
    start = time.monotonic()
    try:
        work.mkdir(parents=True)
        suite = importlib.import_module(name)
        env = environment(work)
        if name != "installer":
            copy_installation(source, work, env)
        if group is None:
            suite.run_suite(work, env, package)
        else:
            suite.run_suite(work, env, package, group=group)
    except Exception:
        detail = traceback.format_exc()
        (work / "failure.log").write_text(detail)
    else:
        detail = None
    finally:
        # Do not retain the 52 MB of cached font copies for each suite.
        fonts = work / "texmf/fonts/truetype/natex"
        if name != "installer" and fonts.exists():
            shutil.rmtree(fonts)
    return name, label, time.monotonic() - start, detail


def results(suites, output, package, jobs):
    if suites == ("installer",):
        yield from run_tasks(suites, output, package, jobs)
        return
    # Build once per invocation, never reuse a previous candidate.
    with tempfile.TemporaryDirectory(dir=output) as directory:
        base = Path(directory)
        install(package, base, environment(base))
        yield from run_tasks(suites, output, package, jobs, base / "texmf")


def run_tasks(suites, output, package, jobs, source=None):
    if jobs == 1:
        for name in suites:
            yield run_suite(name, output, package, source)
        return
    # Keep each group in a private TeX tree. Schedule long groups first.
    plan = []
    for name in suites:
        try:
            groups = getattr(importlib.import_module(name), "GROUPS", None)
        except Exception:
            # Let run_suite record the import traceback without blocking other suites.
            groups = None
        plan.extend((name, group) for group in groups or (None,))
    if len(plan) == 1:
        yield run_suite(suites[0], output, package, source)
        return
    with ProcessPoolExecutor(max_workers=min(jobs, len(plan))) as pool:
        tasks = [pool.submit(run_suite, name, output, package, source, group) for name, group in plan]
        for task in as_completed(tasks):
            yield task.result()


def main():
    parser = argparse.ArgumentParser(prog="./dev test", description=__doc__)
    parser.add_argument("suite", nargs="?", choices=SUITES)
    parser.add_argument("--package", type=Path, help="Use an existing natex installer")
    parser.add_argument("-j", "--jobs", type=int, default=DEFAULT_JOBS,
                        help="Maximum concurrent test workers (default: %(default)s, use 1 for serial execution)")
    args = parser.parse_args()
    if args.jobs < 1:
        parser.error("--jobs must be positive")
    start = time.monotonic()
    if not __debug__:
        parser.error("Disable optimized mode to enable test assertions.")
    parent = ROOT / ".build/tests"
    parent.mkdir(parents=True, exist_ok=True)
    output = Path(tempfile.mkdtemp(dir=parent))
    print(f"Test artifacts: {output}", flush=True)
    if args.package:
        package = args.package.resolve()
        if not package.is_file() or package.name != "natex":
            parser.error("--package requires a file named natex")
    else:
        package = output / "dist/natex"
        subprocess.run([sys.executable, ROOT / "tools/installer/build.py", "--output",
                        package.parent, "--repo", "test/natex"], check=True)
    suites = (args.suite,) if args.suite else SUITES
    failures = set()
    for name, label, elapsed, detail in results(suites, output, package, args.jobs):
        if detail:
            failures.add(name)
            print(detail, file=sys.stderr)
        status = "FAIL" if detail else "PASS"
        print(f"{status}  {label:<20} {elapsed:.1f}s", flush=True)
    print(f"{len(suites) - len(failures)} suites passed, {len(failures)} failed in {time.monotonic() - start:.1f}s")
    return int(bool(failures))


if __name__ == "__main__":
    sys.exit(main())
