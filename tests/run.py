"""Run independent natex suites against one installer."""
import argparse
from concurrent.futures import ProcessPoolExecutor, as_completed
import importlib
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time
import traceback

from support.environment import ROOT, environment, install

SUITES = ("installer", "shared", "narticle", "nbeamer", "ncv")


def run_suite(name, output, package):
    work = output / name
    start = time.monotonic()
    try:
        work.mkdir()
        suite = importlib.import_module(name)
        env = environment(work)
        if name != "installer":
            install(package, work, env)
        suite.run_suite(work, env, package)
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
    return name, time.monotonic() - start, detail


def results(suites, output, package, jobs):
    if jobs == 1 or len(suites) == 1:
        for name in suites:
            yield run_suite(name, output, package)
        return
    # Isolate PyMuPDF and process-wide mocks. Start the longest suites first.
    with ProcessPoolExecutor(max_workers=min(jobs, len(suites))) as pool:
        tasks = [pool.submit(run_suite, name, output, package) for name in reversed(suites)]
        for task in as_completed(tasks):
            yield task.result()


def main():
    parser = argparse.ArgumentParser(prog="./dev test", description=__doc__)
    parser.add_argument("suite", nargs="?", choices=SUITES)
    parser.add_argument("--package", type=Path, help="Use an existing natex installer")
    parser.add_argument("-j", "--jobs", type=int, default=3,
                        help="Maximum concurrent suites (default: 3, use 1 for serial execution)")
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
    failures = 0
    for name, elapsed, detail in results(suites, output, package, args.jobs):
        if detail:
            failures += 1
            print(detail, file=sys.stderr)
        status = "FAIL" if detail else "PASS"
        print(f"{status}  {name:<12} {elapsed:.1f}s", flush=True)
    print(f"{len(suites) - failures} passed, {failures} failed in {time.monotonic() - start:.1f}s")
    return int(bool(failures))


if __name__ == "__main__":
    sys.exit(main())
