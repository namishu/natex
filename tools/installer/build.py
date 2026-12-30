"""Build GitHub Release assets from a checkout."""
import argparse
import os
import re
import tempfile
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


def build(output, repo):
    ref = os.environ.get("GITHUB_REF", "")
    version = ref.removeprefix("refs/tags/") if ref.startswith("refs/tags/") else "dev"
    if not re.fullmatch(r"dev|v[0-9]+\.[0-9]+\.[0-9]+(?:[-+][0-9A-Za-z.+-]+)?", version):
        raise ValueError(f"Invalid release tag: {version}")
    output.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=output, delete=False) as temp:
        temp.write(b"#!/usr/bin/env python3\n")
        installer = Path(temp.name)
    with ZipFile(installer, "a", ZIP_DEFLATED) as bundle:
        sources = sorted(p for p in (ROOT / "tex").rglob("*") if p.suffix in {".cls", ".def", ".sty"})
        names = tuple(p.name for p in sources)
        if len(names) != len(set(names)):
            raise ValueError("Duplicate TeX filenames in package")
        main = (HERE / "cli.py").read_text().replace('DEFAULT_REPO = ""', f'DEFAULT_REPO = {repo!r}')
        bundle.writestr("__main__.py", main)
        bundle.write(HERE / "feedback.py", "feedback.py")
        bundle.writestr("install-api", "1")
        bundle.writestr("doc/latex/natex/version.txt", f"natex {version}\n")
        # Older updaters look for the installed manifest path in the archive.
        # Keep it absent so they cannot publish templates without required fonts.
        bundle.writestr("payload/files.txt", "\n".join(names) + "\n")
        for file in sources:
            bundle.write(file, f"tex/latex/natex/{file.name}")
        for source in (HERE / "font-sources.toml", HERE / "OFL.txt", HERE / "texlive-requirements.txt",
                       ROOT / "LICENSE", ROOT / "README.md"):
            bundle.write(source, f"doc/latex/natex/{source.name}")
    installer.chmod(0o755)
    installer.replace(output / "natex")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / ".build/dist")
    parser.add_argument("--repo", default="", help="GitHub owner/repo embedded in the release CLI")
    args = parser.parse_args()
    build(args.output, args.repo)
