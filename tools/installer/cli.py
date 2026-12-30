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
from time import monotonic
from urllib.error import URLError
from urllib.parse import quote
from urllib.request import Request, urlopen
from zipfile import BadZipFile, ZipFile

from feedback import DOT, OK, WARN, failure, location, paint, step, success, title, warning

DEFAULT_REPO = ""
DOC = Path("doc/latex/natex")
FONT = Path("fonts/truetype/natex")
TEX = Path("tex/latex/natex")
MANIFEST = DOC / "files.txt"
VERSION = DOC / "version.txt"
FONT_MANIFEST = FONT / ".natex-fonts.json"
PACKAGE_FILES = [DOC / n for n in ("README.md", "font-sources.toml", "OFL.txt", "LICENSE")]
TEX_REQUIREMENTS = DOC / "texlive-requirements.txt"
WENKAI_NAMES = ("LXGWWenKai-Light.ttf", "LXGWWenKai-Medium.ttf")
WENKAI_FILES = [FONT / name for name in WENKAI_NAMES]


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def download(url, dest, label):
    request = Request(url, headers={"User-Agent": "natex"})
    with step(f"Downloading {label}") as progress:
        try:
            with urlopen(request, timeout=90) as source, dest.open("wb") as out:
                length = source.headers.get("Content-Length", "")
                total = int(length) if length.isdigit() else None
                start = monotonic()
                size = 0
                while chunk := source.read(128 * 1024):
                    out.write(chunk)
                    size += len(chunk)
                    progress.transfer(size, total, monotonic() - start)
                if total is not None and size != total:
                    raise ValueError(f"Incomplete download of {label}. Please retry.")
                progress.result = f"Downloaded {label} ({size / 1e6:.1f} MB)"
        except (URLError, HTTPException, TimeoutError, ConnectionError) as error:
            raise ValueError(f"Unable to download {label}. Check your network connection and try again.\n"
                             f"    {error}") from error


def command_hint(action):
    python = "py -3" if os.name == "nt" else "python3"
    return f"{python} natex {action}"


def verified(path, expected):
    if digest(path) != expected:
        raise ValueError(f"Checksum mismatch: {path.name}")


def texmf_root(args):
    if not args.texmfhome and not shutil.which("kpsewhich"):
        raise ValueError("Cannot locate TEXMFHOME. Add kpsewhich to PATH or supply --texmfhome DIR.")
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


def read_version(text):
    match = re.fullmatch(r"natex (dev|v\d+\.\d+\.\d+(?:[-+][0-9A-Za-z.+-]+)?)", text.strip())
    return match[1] if match else None


def installed_version(root):
    path = root / VERSION
    check_paths(root, [VERSION])
    if (root / MANIFEST).is_file() and path.is_file():
        return read_version(path.read_text(encoding="utf-8", errors="replace"))
    return None


def installed_files(root):
    check_paths(root, [MANIFEST])
    if not (root / MANIFEST).is_file():
        return []
    files = package_files((root / MANIFEST).read_text())
    if installed_version(root):
        files.append(VERSION)
    return files


def tex_year():
    if shutil.which("xelatex"):
        result = subprocess.run(["xelatex", "--version"], capture_output=True, text=True,
                                errors="replace", check=True)
        match = re.search(r"TeX Live (\d{4})", result.stdout)
        if match:
            return match[1]
    return "Unknown"


def components(files):
    return tuple(DOT.join(f.stem for f in files if f.suffix == suffix)
                 for suffix in (".cls", ".sty"))


def font_label(file):
    return "LXGW WenKai " + file.stem.split("-")[-1]


def lookup_paths(files):
    lookup = shutil.which("kpsewhich")
    if not lookup:
        return {}
    found = {}
    for file in files:
        result = subprocess.run([lookup, file.name], capture_output=True, text=True)
        if result.returncode not in (0, 1):
            result.check_returncode()
        path = result.stdout.strip()
        found[file] = Path(path).resolve() if path else None
    return found


def show_conflicts(root, found):
    # One message per conflicting directory, even if a whole tree is shadowed.
    conflicts = {}
    for file, actual in found.items():
        if actual != root / file:
            key = (file.parent, actual.parent if actual else None)
            conflicts.setdefault(key, []).append(file)
    for (folder, other), files in conflicts.items():
        single = len(files) == 1
        label = files[0].name if single else f"{len(files)} files"
        expected = root / (files[0] if single else folder)
        actual = found[files[0]] if single else other
        warning(f"TeX lookup differs for {label}")
        print(f"    Expected    {location(expected)}")
        print(f"    In use      {location(actual) if actual else 'Not found'}")


def status(args):
    root = texmf_root(args)
    files = installed_files(root)
    missing = []
    invalid = []
    font_version = ""
    if files:
        missing = [f for f in files + WENKAI_FILES if not (root / f).is_file()]
        profile_path = DOC / "font-sources.toml"
        if profile_path not in missing:
            try:
                profile = font_profile(root)
            except (ValueError, KeyError, TypeError):
                invalid.append(profile_path)
            else:
                if profile.get("version"):
                    font_version = " v" + str(profile["version"])
                invalid.extend(f for f in WENKAI_FILES if f not in missing
                               and digest(root / f) != profile["files"][f.name])
    if not files:
        state = paint("Not installed", 33)
    elif missing or invalid:
        state = paint(f"{WARN} Incomplete", 33)
    else:
        state = paint(f"{OK} Installed", 32)
    version = (installed_version(root) or "Unknown") if files else None
    print(f"\n  {title(version)}    {state}\n")
    print(f"  TeX Live      {tex_year()}")
    print(f"  TEXMFHOME     {location(root)}")
    if not files:
        print(f"\n  Run '{command_hint('install')}' to install natex.")
        if not args.verbose:
            return
    elif missing or invalid:
        for folder, label in ((TEX, "Templates & Extensions"), (FONT, "Fonts"), (DOC, "Documentation")):
            problems = [f for f in missing + invalid if f.parent == folder]
            print(f"\n  {paint(WARN, 33) if problems else paint(OK, 32)} {label}")
            for f in problems:
                reason = "Missing" if f in missing else "Invalid"
                print(f"    {reason}  {font_label(f) if folder == FONT else f.name}")
        print(f"\n  Run '{command_hint('install')}' to repair the installation.")
    else:
        classes, extensions = components(files)
        print("\n  " + paint("Templates & Extensions", 1))
        print(f"    {classes}")
        if extensions:
            print(f"    {extensions}")
        print(f"    {location(root / TEX)}")
        print("\n  " + paint("Fonts", 1))
        print(f"    LXGW WenKai{font_version}{DOT}Light{DOT}Medium")
        print(f"    {location(root / FONT)}")
        print("\n  " + paint("Documentation", 1))
        print(f"    {location(root / DOC)}")
    lookups = [f for f in files if f.parent == TEX] or [TEX / f"{name}.cls" for name in
                                                       ("narticle", "nbeamer", "ncv")]
    found = lookup_paths(lookups + WENKAI_FILES)
    if not found:
        warning("TeX lookup unavailable (kpsewhich not found)")
    if files:
        show_conflicts(root, {f: path for f, path in found.items() if f not in missing})
    if args.verbose:
        if files:
            print("\n  Installation files")
            for file in files + WENKAI_FILES:
                print(f"    {root / file}")
        print("\n  TeX lookup from the current directory")
        for file, path in found.items():
            print(f"    {file.name}   {path or 'Not found'}")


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
        print("  natex is not installed.")
        return
    lock = root / ".natex-install.lock"
    lock.mkdir()
    try:
        files = installed_files(root)
        fonts = [FONT / name for name in managed_fonts(root)]
        if (root / FONT_MANIFEST).exists():
            fonts.append(FONT_MANIFEST)
        if not files and not fonts:
            print("  natex is not installed.")
            return
        version = installed_version(root) or "Unknown"
        print(f"\n  {title(version)}\n")
        check_paths(root, files + fonts)
        for folder, label in ((TEX, "templates and extensions"), (FONT, "managed fonts"),
                              (DOC, "documentation")):
            items = [file for file in files + fonts if file.parent == folder]
            if not items:
                continue
            with step(f"Removing {label}"):
                for file in items:
                    (root / file).unlink(missing_ok=True)
                try:
                    (root / folder).rmdir()
                except OSError as error:
                    if error.errno not in (errno.ENOENT, errno.ENOTEMPTY, errno.EEXIST):
                        raise
    finally:
        lock.rmdir()
    success(f"natex {version} uninstalled successfully")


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
        result = subprocess.run(["tlmgr", "install", *missing], stdout=subprocess.PIPE,
                                stderr=subprocess.STDOUT, text=True, errors="replace")
        if result.returncode:
            raise ValueError("Could not install TeX Live dependencies.\n" + result.stdout[-1500:])
        missing = missing_packages()
    if missing:
        raise ValueError("Missing TeX Live packages: " + ", ".join(missing))


def publish(root, stage, work, files, obsolete=(), verify=None):
    replaced = []
    try:
        with step("Installing templates and extensions"):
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
        if verify:
            with step("Verifying installation"):
                verify()
    except (OSError, ValueError):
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
        try:
            download(profile["base_url"] + name, target, font_label(file))
            verified(target, expected)
        except ValueError as error:
            raise ValueError(f"{error}\n    No natex installation files were changed.") from error
        files.append(file)
        owned[name] = expected
    if not files:
        print(f"  {paint(OK, 32)} Fonts already installed", flush=True)
    else:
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
            archive = work / "natex"
            if shutil.which("gh") and subprocess.run(
                ["gh", "auth", "status", "--active"], capture_output=True
            ).returncode == 0:
                with step("Downloading natex installer"):
                    subprocess.run(["gh", "release", "download", *([args.version] if args.version else []),
                                    "--repo", args.repo, "--pattern", "natex", "--dir", str(work)], check=True)
            else:
                release = "download/" + quote(args.version, safe="") if args.version else "latest/download"
                download(f"https://github.com/{args.repo}/releases/{release}/natex", archive, "natex installer")
        label = "Checking update package" if args.command == "update" else "Checking package"
        with step(label), ZipFile(archive) as bundle:
            if "install-api" not in bundle.namelist() or bundle.read("install-api") != b"1":
                raise ValueError("Incompatible installer. Download the target release and run install directly.")
            supports_update = VERSION.as_posix() in bundle.namelist()
        command = [sys.executable, "-I", archive, "install"]
        if args.command == "update" and supports_update:
            command.append("--updating")
        if args.texmfhome:
            command.extend(["--texmfhome", args.texmfhome])
        if not args.with_deps:
            command.append("--no-deps")
        return subprocess.run(command).returncode


def install(args, version):
    root = texmf_root(args)
    previous = installed_version(root) if args.updating else None
    if args.updating and (root / MANIFEST).is_file():
        previous = previous or "Unknown"
    heading = title(version)
    if previous and previous != version:
        heading = title(previous) + " -> " + paint(version, 36)
    print(f"\n  {heading}\n", flush=True)
    with step("Checking environment") as progress:
        if not all(shutil.which(tool) for tool in ("kpsewhich", "xelatex")):
            raise ValueError("Install TeX Live and add its bin directory to PATH first.")
        if tex_year() != "2026":
            raise ValueError("TeX Live 2026 is required.")
        legacy = root / "tex/latex/nbeamer/nbeamer.cls"
        if legacy.exists():
            raise ValueError(f"Found {legacy}. Uninstall the standalone nbeamer package first.")
        root.mkdir(parents=True, exist_ok=True)
        progress.result = "Environment ready (TeX Live 2026)"
    with tempfile.TemporaryDirectory(dir=root) as tmp:
        work = Path(tmp)
        stage = work / "stage"
        with step("Preparing templates"), ZipFile(sys.argv[0]) as bundle:
            manifest = bundle.read("payload/files.txt")
            files = package_files(manifest.decode()) + [VERSION]
            for file in files:
                target = stage / file
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(manifest if file == MANIFEST else bundle.read(file.as_posix()))
        lock = root / ".natex-install.lock"
        lock.mkdir()
        try:
            owned = set(installed_files(root))
            check_paths(root, owned.union(files))
            for file in files:
                if file not in owned and (root / file).exists():
                    raise ValueError(f"Refusing to overwrite unmanaged file: {file}")
            with step("Checking dependencies"):
                install_tex_dependencies(stage / TEX_REQUIREMENTS, args.with_deps)
                if not shutil.which("latexmk"):
                    raise ValueError("Missing latexmk executable")
            font_files = prepare_fonts(root, stage)
            expected = {file: digest(stage / file) for file in files}
            if (previous == version and version != "dev" and not font_files and
                    owned == set(files) and all((root / f).is_file() and digest(root / f) == value
                                                for f, value in expected.items())):
                success(f"natex {version} is already up to date.")
                return

            def verify():
                for file, value in expected.items():
                    verified(root / file, value)
                for name, value in font_profile(root)["files"].items():
                    verified(root / FONT / name, value)

            publish(root, stage, work, files + font_files, owned.difference(files), verify)
        finally:
            lock.rmdir()
    if previous:
        success("natex updated successfully")
        print(f"\n    Previous      {previous}\n    Current       {version}")
    else:
        success(f"natex {version} installed successfully")
        classes, extensions = components(files)
        print(f"\n    Templates     {classes}")
        if extensions:
            print(f"    Extensions    {extensions}")
        print(f"    Fonts         LXGW WenKai Light{DOT}Medium")
    print(f"\n    Location      {location(root)}")
    print(f"\n  Run '{command_hint('status')}' for details.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    try:
        with ZipFile(sys.argv[0]) as bundle:
            version = read_version(bundle.read(VERSION.as_posix()).decode())
    except (BadZipFile, KeyError, UnicodeError):
        parser.error("Invalid installer. Download natex again.")
    if not version:
        parser.error("Invalid installer version")
    parser.add_argument("--version", action="version", version=f"natex {version}")
    actions = parser.add_subparsers(dest="command", required=True)
    for name in ("install", "update"):
        action = actions.add_parser(name)
        action.add_argument("--no-deps", dest="with_deps", action="store_false",
                            help="Check TeX packages without installing missing dependencies")
        action.add_argument("--repo", default=DEFAULT_REPO, help="Trusted GitHub repository providing the installer to run")
        if name == "install":
            action.add_argument("--updating", action="store_true", help=argparse.SUPPRESS)
        source = action.add_mutually_exclusive_group()
        source.add_argument("--version", help="GitHub release tag (default: latest)")
        source.add_argument("--from-dir", type=Path, help="Trusted local directory containing the installer to run")
        action.add_argument("--texmfhome", type=Path)
    info = actions.add_parser("status", help="Show installation paths and TeX file lookup results")
    info.add_argument("--verbose", action="store_true", help="Include individual files and TeX lookup paths")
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
            install(args, version)
    except (OSError, HTTPException, ValueError, KeyError, BadZipFile, subprocess.CalledProcessError) as error:
        action = "update" if getattr(args, "updating", False) else args.command
        failure({"install": "Installation failed", "update": "Update failed",
                 "uninstall": "Uninstall failed", "status": "Status check failed"}[action])
        parser.exit(1, f"    {error}\n")


if __name__ == "__main__":
    main()
