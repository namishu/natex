"""Run independent natex suites against one installer."""
import argparse
import importlib
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import traceback

from support.environment import ROOT, environment, install

SUITES = ("installer", "shared", "narticle", "nbeamer")


def main():
    parser = argparse.ArgumentParser(prog="./dev test", description=__doc__)
    parser.add_argument("suite", nargs="?", choices=SUITES)
    parser.add_argument("--package", type=Path, help="Use an existing natex installer")
    args = parser.parse_args()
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
    for name in suites:
        work = output / name
        work.mkdir()
        start = time.monotonic()
        try:
            suite = importlib.import_module(name)
            env = environment(work)
            if name != "installer":
                install(package, work, env)
            suite.run_suite(work, env, package)
        except Exception:
            failures += 1
            detail = traceback.format_exc()
            (work / "failure.log").write_text(detail)
            print(detail, file=sys.stderr)
            status = "FAIL"
        else:
            status = "PASS"
        print(f"{status}  {name:<12} {time.monotonic() - start:.1f}s", flush=True)
    print(f"{len(suites) - failures} passed, {failures} failed")
    return int(bool(failures))


if __name__ == "__main__":
    sys.exit(main())
