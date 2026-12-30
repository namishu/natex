"""Installation conflicts and font ownership, with offline release fixtures."""
import hashlib
from zipfile import ZipFile

from support.environment import run, seed_fonts


def check_conflicts(work, env, cli, package):
    home = work / "upgrade"
    seed_fonts(home)
    options = ["--no-deps", "--texmfhome", str(home)]
    custom = home / "tex/latex/natex/ncv.cls"
    custom.parent.mkdir(parents=True)
    custom.write_text("% personal")
    assert "ncv.cls" in run(cli + ["install", *options], work, env, expected=1)
    assert list(custom.parent.iterdir()) == [custom]
    assert custom.read_text() == "% personal"

    # Reproduce an installation whose manifest predates the CV class.
    legacy = work / "legacy"
    legacy.mkdir()
    with ZipFile(package) as src, ZipFile(legacy / "natex", "w") as dst:
        for name in src.namelist():
            if name.startswith("tex/latex/natex/ncv"):
                continue
            data = src.read(name)
            if name.endswith("/files.txt"):
                data = b"".join(line for line in data.splitlines(True) if not line.startswith(b"ncv"))
            dst.writestr(name, data)
    run(cli + ["install", "--from-dir", str(legacy), *options], work, env)
    update = cli + ["update", "--from-dir", str(package.parent), *options]
    before = {p: p.read_bytes() for p in home.rglob("*") if p.is_file()}
    assert "ncv.cls" in run(update, work, env, expected=1)
    assert before == {p: p.read_bytes() for p in home.rglob("*") if p.is_file()}
    custom.rename(custom.with_suffix(".saved"))
    run(update, work, env)
    assert custom.is_file()
    assert custom.with_suffix(".saved").read_text() == "% personal"
    for file in (home / "fonts/truetype/natex").glob("*.ttf"):
        file.unlink()


def check_fonts(work, env, cli, package):
    home = work / "font-home"
    source = work / "font-source"
    source.mkdir()
    names = ["LXGWWenKai-Light.ttf", "LXGWWenKai-Medium.ttf"]
    manifest = f'[wenkai]\nbase_url = "{source.as_uri()}/"\n[wenkai.files]\n'
    for name in names:
        data = name.encode()
        (source / name).write_bytes(data)
        manifest += f'"{name}" = "{hashlib.sha256(data).hexdigest()}"\n'
    with ZipFile(package) as src, ZipFile(source / "natex", "w") as dst:
        for name in src.namelist():
            dst.writestr(name, manifest if name.endswith("/font-sources.toml") else src.read(name))
    options = ["--texmfhome", str(home)]
    install = cli + ["install", "--no-deps", "--from-dir", str(source), *options]
    remove = cli + ["uninstall", *options]
    light, medium = [home / "fonts/truetype/natex" / name for name in names]
    light.parent.mkdir(parents=True)
    light.write_bytes(b"personal")
    assert "unrecognized" in run(install + ["--no-fonts"], work, env, expected=2)
    assert "unmanaged font" in run(install, work, env, expected=1)
    assert not (home / "tex/latex/natex").exists()
    assert light.read_bytes() == b"personal"

    # Even a matching, pre-existing font belongs to the user.
    light.write_bytes(names[0].encode())
    run(install, work, env)
    run(install, work, env)
    assert medium.read_bytes() == names[1].encode()
    run(remove, work, env)
    assert light.exists() and not medium.exists()
    run(install, work, env)
    medium.write_bytes(b"replacement")
    run(remove, work, env)
    assert light.exists() and medium.read_bytes() == b"replacement"

    # No partial publication after a failed download or checksum.
    light.unlink()
    medium.unlink()
    incomplete = work / "incomplete"
    incomplete.mkdir()
    with ZipFile(source / "natex") as src, ZipFile(incomplete / "natex", "w") as dst:
        for name in src.namelist():
            data = src.read(name)
            if name.endswith("/font-sources.toml"):
                data = data[:data.index(names[1].encode()) - 1]
            dst.writestr(name, data)
    error = run(cli + ["install", "--no-deps", "--from-dir", str(incomplete), *options],
                work, env, expected=1)
    assert "both WenKai weights" in error
    assert not light.exists() and not medium.exists()

    remote = source / names[1]
    remote.unlink()
    failure = run(install, work, env, expected=1)
    assert "Installation failed" in failure and "Unable to download LXGW WenKai Medium" in failure
    assert "successfully" not in failure and "try again" in failure
    remote.write_bytes(b"corrupt")
    assert "Checksum mismatch" in run(install, work, env, expected=1)
    assert not light.exists() and not medium.exists()
    assert not (home / "tex/latex/natex").exists()
    remote.write_bytes(names[1].encode())

    # A clean install owns both fonts. An update retains that record.
    run(install, work, env)
    run(cli + ["update", "--from-dir", str(source), *options], work, env)
    assert light.is_file() and medium.is_file()
    changed = work / "changed"
    changed.mkdir()
    with ZipFile(source / "natex") as src, ZipFile(changed / "natex", "w") as dst:
        for name in src.namelist():
            data = src.read(name)
            if name.endswith("/font-sources.toml"):
                data = data.replace(hashlib.sha256(names[1].encode()).hexdigest().encode(), b"0" * 64)
            if name.endswith("narticle.cls"):
                data += b"% candidate"
            dst.writestr(name, data)
    before = {p: p.read_bytes() for p in home.rglob("*") if p.is_file()}
    error = run(cli + ["update", "--from-dir", str(changed), *options], work, env, expected=1)
    assert "Checksum mismatch" in error
    assert before == {p: p.read_bytes() for p in home.rglob("*") if p.is_file()}
    medium.write_bytes(b"corrupt")
    assert "Incomplete" in run(cli + ["status", *options], work, env)
    medium.write_bytes(names[1].encode())
    run(remove, work, env)
    assert not light.parent.exists()
