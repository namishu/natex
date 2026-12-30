"""Run explicitly ordered checks and reject omissions from the suite list."""
from collections import Counter
from importlib import import_module
from inspect import isfunction
from pathlib import Path
from time import monotonic


def run_checks(suite, checks, work, *args, group=None):
    # Validate the entire suite even when this worker runs just one group.
    if isinstance(checks, dict):
        registered = tuple(fn for items in checks.values() for fn in items)
        checks = registered if group is None else checks[group]
    else:
        registered = checks
    directory = Path(import_module(suite).__file__).parent
    expected = set()
    for source in sorted(directory.glob("*.py")):
        module = import_module(suite if source.stem == "__init__" else f"{suite}.{source.stem}")
        expected.update(fn for name, fn in vars(module).items()
                        if name.startswith("check_") and isfunction(fn)
                        and fn.__module__ == module.__name__)
    counts = Counter(registered)
    for fn in expected | counts.keys():
        if counts[fn] != 1:
            raise ValueError(f"{fn.__module__}.{fn.__name__} registered {counts[fn]} times")

    failures = []
    with (work / "checks.log").open("w", encoding="utf-8") as log:
        for check in checks:
            name = f"{check.__module__}.{check.__name__}"
            start = monotonic()
            try:
                check(work, *args)
            except Exception as error:
                status = "FAIL"
                error.add_note(name)
                failures.append(error)
            else:
                status = "PASS"
            print(f"{status} {name} {monotonic() - start:.2f}s", file=log, flush=True)
    if failures:
        raise ExceptionGroup(f"{suite} regression failures", failures)
