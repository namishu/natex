"""Run commands against a private installation of one candidate package."""
import hashlib
import os
import shutil
import subprocess
import sys
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def run(command, cwd, env, expected=0):
    result = subprocess.run(command, cwd=cwd, env=env, text=True, errors="replace",
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    if result.returncode != expected:
        raise RuntimeError(f"{command} returned {result.returncode} in {cwd}\n{result.stdout[-4000:]}")
    return result.stdout


def environment(work):
    env = dict(os.environ, TEXMFHOME=str(work / "texmf"))
    for key in ("TEXINPUTS", "TTFONTS", "OPENTYPEFONTS"):
        env.pop(key, None)
    return env


def find_font(name, checksum, cache):
    path = cache / name
    if not path.is_file():
        result = subprocess.run(["kpsewhich", name], text=True, capture_output=True)
        if result.returncode or not result.stdout.strip():
            raise FileNotFoundError(f"Missing {name}. Install natex with fonts or populate {cache}.")
        path = Path(result.stdout.strip()).resolve()
    with path.open("rb") as fp:
        if hashlib.file_digest(fp, "sha256").hexdigest() != checksum:
            raise ValueError(f"Font checksum mismatch: {path}")
    return path


def seed_fonts(tree):
    profile = tomllib.loads((ROOT / "tools/installer/font-sources.toml").read_text())["wenkai"]
    target = tree / "fonts/truetype/natex"
    target.mkdir(parents=True, exist_ok=True)
    for name, checksum in profile["files"].items():
        shutil.copyfile(find_font(name, checksum, ROOT / ".cache/fonts"), target / name)


def install(package, work, env):
    seed_fonts(work / "texmf")
    run([sys.executable, package, "install", "--no-deps"], work, env)


def copy_installation(source, work, env):
    # Never hard-link: missing-font cases modify the private installation.
    shutil.copytree(source, work / "texmf")
    for name in ("narticle.cls", "nbeamer.cls", "ncv.cls"):
        found = Path(run(["kpsewhich", name], work, env).strip())
        assert found.is_relative_to(work / "texmf"), found
