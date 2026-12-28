"""Build GitHub Release assets from a checkout."""
import argparse
import tempfile
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED

ROOT = Path(__file__).resolve().parents[1]


def build(output, repo):
    output.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=output, delete=False) as temp:
        temp.write(b"#!/usr/bin/env python3\n")
        installer = Path(temp.name)
    with ZipFile(installer, "a", ZIP_DEFLATED) as bundle:
        sources = sorted(p for p in (ROOT / "tex").rglob("*") if p.suffix in {".cls", ".def", ".sty"})
        names = tuple(p.name for p in sources)
        if len(names) != len(set(names)):
            raise ValueError("Duplicate TeX filenames in package")
        main = (ROOT / "tools/natex").read_text().replace('DEFAULT_REPO = ""', f'DEFAULT_REPO = {repo!r}')
        bundle.writestr("__main__.py", main)
        bundle.writestr("doc/latex/natex/files.txt", "\n".join(names) + "\n")
        for file in sources:
            bundle.write(file, f"tex/latex/natex/{file.name}")
        bundle.write(ROOT / "font-sources.toml", "doc/latex/natex/font-sources.toml")
        bundle.write(ROOT / "fonts/OFL.txt", "doc/latex/natex/OFL.txt")
        bundle.write(ROOT / "texlive-requirements.txt", "doc/latex/natex/texlive-requirements.txt")
        bundle.write(ROOT / "LICENSE", "doc/latex/natex/LICENSE")
        bundle.write(ROOT / "README.md", "doc/latex/natex/README.md")
    installer.chmod(0o755)
    installer.replace(output / "natex")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / ".build/dist")
    parser.add_argument("--repo", default="", help="GitHub owner/repo embedded in the release CLI")
    args = parser.parse_args()
    build(args.output, args.repo)
