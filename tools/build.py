"""Build a standalone Python zipapp and its Homebrew distribution files."""
import argparse
import gzip
import hashlib
import io
import os
import re
import sys
import tarfile
import tempfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from threadline import VERSION  # noqa: E402

FILES = ["__init__.py", "__main__.py", "database.py", "demo.py", "desktop.py", "export.py",
         "server.py", "service.py", "media.py", "cabin.png", "sunset.mp4", "night.mp4",
         "static/app.js", "static/gallery.js", "static/index.html", "static/style.css", "static/icon.png"]


def put(archive, name, payload):
    item = zipfile.ZipInfo(name, (2025, 1, 1, 0, 0, 0))
    item.compress_type = zipfile.ZIP_DEFLATED
    item.external_attr = 0o644 << 16
    archive.writestr(item, payload)


def build(directory, public=None):
    directory.mkdir(parents=True, exist_ok=True)
    output = directory/"threadline.pyz"
    with tempfile.NamedTemporaryFile(dir=directory, delete=False) as handle:
        handle.write(b"#!/usr/bin/env python3\n")
        with zipfile.ZipFile(handle, "w") as archive:
            put(archive, "__main__.py", "from threadline.__main__ import main\nmain()\n")
            put(archive, "LICENSE", (ROOT / "LICENSE").read_bytes())
            for file in FILES:
                put(archive, "threadline/"+file, (ROOT/"threadline"/file).read_bytes())
    os.replace(handle.name, output)
    output.chmod(0o755)
    tar = directory/f"threadline-{VERSION}.tar.gz"
    content = output.read_bytes()
    with tar.open("wb") as raw, gzip.GzipFile(fileobj=raw, mode="wb", mtime=0, filename="") as gz:
        with tarfile.open(fileobj=gz, mode="w") as archive:
            item = tarfile.TarInfo(f"threadline-{VERSION}/threadline.pyz")
            item.size = len(content)
            item.mode = 0o755
            archive.addfile(item, io.BytesIO(content))
    sha = hashlib.sha256(tar.read_bytes()).hexdigest()
    url = tar.resolve().as_uri()
    homepage = ""
    if public:
        if not re.fullmatch(r"[\w.-]+/[\w.-]+", public):
            raise ValueError("Use OWNER/REPOSITORY for the GitHub project.")
        homepage = f'  homepage "https://github.com/{public}"\n'
        url = f"https://github.com/{public}/releases/download/v{VERSION}/{tar.name}"
    formula = (ROOT/"tools"/"threadline.rb.in").read_text()
    for key, value in (("VERSION",VERSION),("SHA256",sha),("URL",url),("HOMEPAGE",homepage)):
        formula = formula.replace("@"+key+"@", value)
    (directory/"threadline.rb").write_text(formula)
    return output


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out",type=Path,default=ROOT/"dist")
    parser.add_argument("--github",help="Generate a release formula for OWNER/REPOSITORY")
    args = parser.parse_args()
    print(build(args.out, args.github))
