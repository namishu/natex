#!/usr/bin/env python3
"""Install natex into a personal TeX tree (Python 3.11+)."""
import argparse
import errno
import hashlib
import json
import os
import re
from pathlib import Path
import shutil
import subprocess
import sys
from http.client import HTTPException
import tempfile
import tomllib
from urllib.parse import quote
from urllib.request import Request, urlopen
from zipfile import BadZipFile, ZipFile

DEFAULT_REPO = ""
DOC = Path("doc/latex/natex")
FONT = Path("fonts/truetype/natex")
TEX = Path("tex/latex/natex")
MANIFEST = DOC / "files.txt"
FONT_MANIFEST = FONT / ".natex-fonts.json"
PACKAGE_FILES = [DOC / n for n in ("README.md", "font-sources.toml", "OFL.txt", "LICENSE")]
TEX_REQUIREMENTS = DOC / "texlive-requirements.txt"
WENKAI_NAMES = ("LXGWWenKai-Light.ttf", "LXGWWenKai-Medium.ttf")
WENKAI_FILES = [FONT / name for name in WENKAI_NAMES]


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def download(url, dest):
    request = Request(url, headers={"User-Agent": "natex"})
    with urlopen(request, timeout=90) as source, dest.open("wb") as out:
        shutil.copyfileobj(source, out)


def verified(path, expected):
    if digest(path) != expected:
        raise ValueError(f"Checksum mismatch: {path.name}")


def texmf_root(args):
    root = args.texmfhome or Path(subprocess.check_output(
        ["kpsewhich", "-var-value=TEXMFHOME"], text=True).strip())
    return root.expanduser().resolve()


def package_files(manifest):
    names = manifest.splitlines()
    if len(names) != len(set(names)) or not {"narticle.cls", "nbeamer.cls"}.issubset(names) or not all(
        re.fullmatch(r"n[a-z0-9-]+\.(cls|def|sty)", name) for name in names
    ):
        raise ValueError("Invalid natex file list")
    return [TEX / name for name in names] + PACKAGE_FILES + [TEX_REQUIREMENTS, MANIFEST]


def status(args):
    lookup = shutil.which("kpsewhich")
    if not lookup and not args.texmfhome:
        raise ValueError("Cannot locate TEXMFHOME. Add kpsewhich to PATH or supply --texmfhome DIR.")
    root = texmf_root(args)
    print(f"Installation root: {root}")
    manifest = root / MANIFEST
    if manifest.is_file():
        files = package_files(manifest.read_text())
        missing = [file for file in files if not (root / file).is_file()]
        missing.extend(file for file in WENKAI_FILES if not (root / file).is_file())
        invalid = []
        if (root / DOC / "font-sources.toml").is_file():
            profile = font_profile(root)
            invalid = [file for file in WENKAI_FILES if file not in missing
                       and digest(root / file) != profile["files"][file.name]]
        print("natex: incomplete" if missing or invalid else "natex: installed")
        for file in invalid:
            print(f"  Checksum mismatch: {file}")
        for file in missing:
            print(f"  Missing: {file}")
    else:
        print("natex: no installation manifest")
    print(f"Classes and extensions: {root / TEX}")
    print(f"Documentation: {root / DOC}")
    for file in WENKAI_FILES:
        print(f"{file.name}: {root / file if (root / file).is_file() else 'not installed here'}")

    # Keep the real search path, even when inspecting a different installation.
    if not lookup:
        print("TeX lookup unavailable (kpsewhich not found)")
        return
    print("TeX lookup from the current directory:")
    for file in [TEX / "narticle.cls", TEX / "nbeamer.cls", TEX / "ncv.cls", *WENKAI_FILES]:
        result = subprocess.run([lookup, file.name], stdout=subprocess.PIPE, text=True)
        if result.returncode not in (0, 1):
            result.check_returncode()
        path = result.stdout.strip()
        print(f"  {file.name}: {Path(path).resolve() if path else 'not found'}")


def check_paths(root, files):
    for file in files:
        path = root / file
        if path.is_symlink() or path.parent.resolve() != path.parent:
            raise ValueError(f"Refusing redirected installation path: {file}")
        if path.exists() and not path.is_file():
            raise ValueError(f"Expected a regular file: {file}")


def managed_fonts(root):
    # Older installations have no ownership record. Never infer it from a filename.
    check_paths(root, [FONT_MANIFEST])
    record = root / FONT_MANIFEST
    if not record.exists():
        return {}
    entries = json.loads(record.read_text(encoding="utf-8"))
    if not isinstance(entries, dict) or any(
        name not in WENKAI_NAMES
        or not isinstance(value, str) or not re.fullmatch("[0-9a-f]{64}", value)
        for name, value in entries.items()
    ):
        raise ValueError("Invalid natex font ownership record")
    check_paths(root, [FONT / name for name in entries])
    return {name: value for name, value in entries.items()
            if (root / FONT / name).is_file() and digest(root / FONT / name) == value}


def uninstall(args):
    root = texmf_root(args)
    if not root.exists():
        print(f"No installation in {root}")
        return
    lock = root / ".natex-install.lock"
    lock.mkdir()
    try:
        files = [FONT / name for name in managed_fonts(root)]
        if (root / FONT_MANIFEST).exists():
            files.append(FONT_MANIFEST)
        if (root / MANIFEST).is_file():
            check_paths(root, [MANIFEST])
            files.extend(package_files((root / MANIFEST).read_text()))
        check_paths(root, files)
        directories = {file.parent for file in files}
        for file in files:
            (root / file).unlink(missing_ok=True)
        for directory in directories:
            try:
                (root / directory).rmdir()
            except OSError as error:
                if error.errno not in (errno.ENOENT, errno.ENOTEMPTY, errno.EEXIST):
                    raise
    finally:
        lock.rmdir()
    print(f"Removed natex from {root}")


def install_tex_dependencies(manifest, install_missing):
    packages = [line.partition("#")[0].strip() for line in manifest.read_text().splitlines()]
    packages = [name for name in packages if name]
    if not packages or not all(re.fullmatch(r"[a-z0-9][a-z0-9.-]*", name) for name in packages):
        raise ValueError("Invalid TeX Live package list")
    if not shutil.which("tlmgr"):
        raise ValueError("Install TeX Live with tlmgr and add its bin directory to PATH first.")

    def missing_packages():
        installed = set(subprocess.check_output(
            ["tlmgr", "info", "--only-installed", "--data", "name"], text=True
        ).splitlines())
        return [name for name in packages if name not in installed]

    missing = missing_packages()
    if missing and install_missing:
        subprocess.run(["tlmgr", "install", *missing], check=True)
        missing = missing_packages()
    if missing:
        raise ValueError("Missing TeX Live packages: " + ", ".join(missing))


def publish(root, stage, work, files, obsolete=()):
    replaced = []
    try:
        for file in [*files, *obsolete]:
            dest = root / file
            dest.parent.mkdir(parents=True, exist_ok=True)
            backup = None
            if dest.exists():
                backup = work / "previous" / file
                backup.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(dest, backup)
            if file in obsolete:
                dest.unlink(missing_ok=True)
            else:
                os.replace(stage / file, dest)
            replaced.append((dest, backup))
    except OSError:
        for dest, backup in reversed(replaced):
            if backup is None:
                dest.unlink(missing_ok=True)
            else:
                os.replace(backup, dest)
        raise


def font_profile(root):
    profile = tomllib.loads((root / DOC / "font-sources.toml").read_text())["wenkai"]
    files = profile["files"]
    if (not isinstance(files, dict) or set(files) != set(WENKAI_NAMES) or
            not all(isinstance(v, str) and re.fullmatch("[0-9a-f]{64}", v) for v in files.values())):
        raise ValueError("Expected checksums for both WenKai weights")
    return profile


def prepare_fonts(root, stage):
    files = []
    owned = managed_fonts(root)
    profile = font_profile(stage)
    check_paths(root, WENKAI_FILES)
    for name, expected in profile["files"].items():
        file = FONT / name
        if (root / file).is_file():
            if (owned.get(name) or digest(root / file)) == expected:
                continue
            if name not in owned:
                raise ValueError(f"Refusing to overwrite unmanaged font: {file}")
        target = stage / file
        target.parent.mkdir(parents=True, exist_ok=True)
        print(f"Downloading font {name}...", flush=True)
        download(profile["base_url"] + name, target)
        verified(target, expected)
        files.append(file)
        owned[name] = expected
    if files:
        (stage / FONT_MANIFEST).write_text(json.dumps(owned, sort_keys=True), encoding="utf-8")
        files.append(FONT_MANIFEST)
    return files


def install_target(args):
    """Run the selected release's own installer before taking any tree lock."""
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        if args.from_dir:
            archive = (args.from_dir / "natex").resolve()
        else:
            if not args.repo:
                raise ValueError("Supply --repo OWNER/REPOSITORY or --from-dir DIST")
            print("Downloading natex installer...", flush=True)
            archive = work / "natex"
            if shutil.which("gh") and subprocess.run(
                ["gh", "auth", "status", "--active"], capture_output=True
            ).returncode == 0:
                subprocess.run(["gh", "release", "download", *([args.version] if args.version else []),
                                "--repo", args.repo, "--pattern", "natex", "--dir", str(work)], check=True)
            else:
                release = "download/" + quote(args.version, safe="") if args.version else "latest/download"
                download(f"https://github.com/{args.repo}/releases/{release}/natex", archive)
        with ZipFile(archive) as bundle:
            if "install-api" not in bundle.namelist() or bundle.read("install-api") != b"1":
                raise ValueError("Incompatible installer. Download the target release and run install directly.")
        command = [sys.executable, "-I", archive, "install"]
        if args.texmfhome:
            command.extend(["--texmfhome", args.texmfhome])
        if not args.with_deps:
            command.append("--no-deps")
        return subprocess.run(command).returncode


def install(args):
    if not all(shutil.which(tool) for tool in ("kpsewhich", "xelatex")):
        raise ValueError("Installation failed: install TeX Live and add its bin directory to PATH first.")
    if "TeX Live 2026" not in subprocess.check_output(["xelatex", "--version"], text=True, errors="replace"):
        raise ValueError("TeX Live 2026 is required.")
    root = texmf_root(args)
    legacy = root / "tex/latex/nbeamer/nbeamer.cls"
    if legacy.exists():
        raise ValueError(f"Found {legacy}. Uninstall the standalone nbeamer package first.")
    root.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=root) as tmp:
        work = Path(tmp)
        archive = Path(sys.argv[0]).resolve()
        print("Preparing template files...", flush=True)
        stage = work / "stage"
        with ZipFile(archive) as bundle:
            manifest = bundle.read("payload/files.txt")
            files = package_files(manifest.decode())
            for file in files:
                target = stage / file
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(manifest if file == MANIFEST else bundle.read(file.as_posix()))
        lock = root / ".natex-install.lock"
        lock.mkdir()
        try:
            check_paths(root, [MANIFEST])
            previous = root / MANIFEST
            owned = set(package_files(previous.read_text())) if previous.is_file() else set()
            check_paths(root, owned.union(files))
            for file in files:
                if file not in owned and (root / file).exists():
                    raise ValueError(f"Refusing to overwrite unmanaged file: {file}")
            print("Checking TeX Live dependencies...", flush=True)
            install_tex_dependencies(stage / TEX_REQUIREMENTS, args.with_deps)
            if not shutil.which("latexmk"):
                raise ValueError("Missing latexmk executable")
            font_files = prepare_fonts(root, stage)
            print("Installing template and extensions...", flush=True)
            publish(root, stage, work, files + font_files, owned.difference(files))
        finally:
            lock.rmdir()
    print(f"Installed natex in {root}\nClasses and extensions: {root / TEX}\nDocumentation: {root / DOC}")
    print(f"WenKai fonts: {root / FONT}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    actions = parser.add_subparsers(dest="command", required=True)
    for name in ("install", "update"):
        action = actions.add_parser(name)
        action.add_argument("--no-deps", dest="with_deps", action="store_false",
                            help="Check TeX packages without installing missing dependencies")
        action.add_argument("--repo", default=DEFAULT_REPO, help="Trusted GitHub repository providing the installer to run")
        source = action.add_mutually_exclusive_group()
        source.add_argument("--version", help="GitHub release tag (default: latest)")
        source.add_argument("--from-dir", type=Path, help="Trusted local directory containing the installer to run")
        action.add_argument("--texmfhome", type=Path)
    info = actions.add_parser("status", help="Show installation paths and TeX file lookup results")
    info.add_argument("--texmfhome", type=Path, help="Inspect a custom installation directory")
    removal = actions.add_parser("uninstall")
    removal.add_argument("--texmfhome", type=Path)
    try:
        args = parser.parse_args()
        if args.command == "status":
            status(args)
        elif args.command == "uninstall":
            uninstall(args)
        elif args.from_dir or args.command == "update" or args.version or args.repo != DEFAULT_REPO:
            sys.exit(install_target(args))
        else:
            install(args)
    except (OSError, HTTPException, ValueError, KeyError, BadZipFile, subprocess.CalledProcessError) as error:
        parser.exit(1, f"natex: {error}\n")


if __name__ == "__main__":
    main()
