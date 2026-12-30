"""Exercise one install/update/uninstall lifecycle in an isolated TeX tree."""
import sys
from pathlib import Path
from zipfile import ZipFile

from support.checks import run_checks
from support.environment import run, seed_fonts
from .test_rollback import check_rollback
from .test_ownership import check_conflicts, check_fonts


def run_suite(work, env, package, group=None):
    run_checks(__name__, GROUPS, work, env, [sys.executable, package], package, group=group)


def check_lifecycle(work, env, cli, package):
    tree = work / "texmf"
    options = ["--from-dir", str(package.parent), "--texmfhome", str(tree)]
    version = run(cli + ["--version"], work, env).strip()
    assert version.startswith("natex ")
    info = run(cli + ["status"], work, env)
    assert "Not installed" in info and not tree.exists() and "natex install" in info
    assert ".cls" not in info and "Templates" not in info
    legacy = tree / "tex/latex/nbeamer/nbeamer.cls"
    legacy.parent.mkdir(parents=True)
    legacy.write_text("% standalone")
    assert "standalone" in run(cli + ["install", "--no-deps", *options], work, env, expected=1)
    assert legacy.read_text() == "% standalone"
    legacy.unlink()
    seed_fonts(tree)
    report = run(cli + ["install", "--no-deps", *options], work, env)
    assert f"{version} installed successfully" in report and "Fonts already installed" in report
    assert "Verifying installation" in report and "\x1b" not in report
    assert Path(run(["kpsewhich", "nbeamer.cls"], work, env).strip()).is_relative_to(tree)
    assert Path(run(["kpsewhich", "narticle.cls"], work, env).strip()).is_relative_to(tree)
    info = run(cli + ["status"], work, env)
    assert version in info and "Installed" in info and "Incomplete" not in info
    assert all(name in info for name in ("narticle", "nbeamer-code", "ncv", "LXGW WenKai", "TeX Live"))
    assert ".cls" not in info and ".ttf" not in info and "TeX lookup" not in info, info
    assert all(info.count(str(tree / path)) == 1 for path in
               ("tex/latex/natex", "fonts/truetype/natex", "doc/latex/natex"))
    shadow = work / "narticle.cls"
    shadow.write_text("% project override")
    conflict = run(cli + ["status"], work, env)
    assert "TeX lookup differs" in conflict and str(shadow) in conflict
    assert str(tree / "tex/latex/natex/narticle.cls") in conflict
    shadow.unlink()
    info = run(cli + ["status", "--verbose"], work, env)
    assert str(tree / "tex/latex/natex/narticle.cls") in info
    other = work / "other"
    info = run(cli + ["status", "--verbose", "--texmfhome", str(other)], work, env)
    assert str(other) in info and not other.exists() and "Not installed" in info
    assert str(tree / "tex/latex/natex/nbeamer.cls") in info

    installed = tree / "fonts/truetype/natex"
    names = ["LXGWWenKai-Light.ttf", "LXGWWenKai-Medium.ttf"]
    originals = {name: (installed / name).read_bytes() for name in names}
    stamps = {p.name: p.stat().st_mtime_ns for p in installed.iterdir()}
    record = tree / "doc/latex/natex/version.txt"
    record.unlink()
    assert "natex Unknown" in run(cli + ["status"], work, env)
    # An older CLI must pick up new classes from the downloaded release.
    future = work / "future"
    future.mkdir()
    manifest = "payload/files.txt"
    with ZipFile(package) as old, ZipFile(future / "natex", "w") as new:
        for name in old.namelist():
            data = old.read(name)
            if name == "doc/latex/natex/version.txt":
                data = b"natex v999.0.1\n"
            if name == "__main__.py":
                data = b'print("Running future installer")\n' + data
            new.writestr(name, data + b"nexample.cls\n" if name == manifest else data)
        new.writestr("tex/latex/natex/nexample.cls", "% fixture")
    update = cli + ["update", "--from-dir", str(future), "--texmfhome", str(tree)]
    report = run(update, work, env)
    assert "Running future installer" in report and "updated successfully" in report
    assert "Previous      Unknown" in report and "Current       v999.0.1" in report
    assert "natex v999.0.1" in run(cli + ["status"], work, env)
    assert run(cli + ["--version"], work, env).strip() == version
    assert "already up to date" in run(update, work, env)
    extra_class = tree / "tex/latex/natex/nexample.cls"
    assert extra_class.exists()
    extra_class.unlink()
    info = run(cli + ["status"], work, env)
    assert "Incomplete" in info and "nexample.cls" in info and "repair" in info
    info = run(cli + ["status", "--verbose"], work, env)
    assert all(str(installed / name) in info for name in names)
    assert "already up to date" not in run(update, work, env)
    assert extra_class.read_text() == "% fixture"
    run(cli + ["update", *options], work, env)
    assert not (tree / "tex/latex/natex/nexample.cls").exists()
    assert stamps == {p.name: p.stat().st_mtime_ns for p in installed.iterdir()}
    assert all((installed / name).read_bytes() == originals[name] for name in names)

    # A corrupt update must fail before publishing any files.
    classes = tree / "tex/latex/natex"
    # Distinguish the installed copy from the archive so an early overwrite is observable.
    cls = classes / "nbeamer.cls"
    cls.write_bytes(cls.read_bytes() + b"\n% local test marker\n")
    before_update = {p.relative_to(tree): p.read_bytes() for p in tree.rglob("*") if p.is_file()}
    corrupt = work / "corrupt"
    corrupt.mkdir()
    (corrupt / "natex").write_bytes(b"incomplete installer")
    assert "zip file" in run(cli + ["update", "--from-dir", str(corrupt),
                                    "--texmfhome", str(tree)], work, env, expected=1)
    assert before_update == {p.relative_to(tree): p.read_bytes() for p in tree.rglob("*") if p.is_file()}
    # Reject an unsupported protocol before running any code from the target.
    with ZipFile(future / "natex", "w") as new:
        new.writestr("install-api", "2")
        new.writestr("__main__.py", "raise SystemExit(42)")
    assert "Incompatible installer" in run(update, work, env, expected=1)
    with ZipFile(package) as old, ZipFile(future / "natex", "w") as new:
        assert "doc/latex/natex/files.txt" not in old.namelist()  # Block pre-API updaters.
        for name in old.namelist():
            data = old.read(name)
            if name.endswith("/texlive-requirements.txt"):
                data += b"\nnatex-missing-test-package\n"
            new.writestr(name, data)
    error = run(update + ["--no-deps"], work, env, expected=1)
    assert "Missing TeX Live packages: natex-missing-test-package" in error
    assert before_update == {p.relative_to(tree): p.read_bytes() for p in tree.rglob("*") if p.is_file()}
    remove = cli + ["uninstall", "--texmfhome", str(tree)]
    extra = classes / "my-theme.sty"
    extra.write_text("% user file")
    assert "uninstalled successfully" in run(remove, work, env)
    assert "not installed" in run(remove, work, env)
    assert list(classes.iterdir()) == [extra]
    assert not (tree / "doc/latex/natex").exists()
    assert all((installed / name).read_bytes() == originals[name] for name in names)
    assert extra.read_text() == "% user file"
    for name in names:
        (installed / name).unlink()


GROUPS = {
    "fonts": (check_fonts,),
    "lifecycle": (check_conflicts, check_rollback, check_lifecycle),
}
