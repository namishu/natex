"""Run commands against a private installation of one candidate package."""
import os
from pathlib import Path
import subprocess
import sys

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


def install(package, work, env):
    run([sys.executable, package, "install", "--no-deps", "--no-fonts"], work, env)
    for name in ("narticle.cls", "nbeamer.cls", "ncv.cls"):
        found = Path(run(["kpsewhich", name], work, env).strip())
        assert found.is_relative_to(work / "texmf"), found
