"""Verify the standalone helper before packaging and include its license notices."""
import json
import shutil
import subprocess
import sys
import sysconfig
import tempfile
from importlib.metadata import distribution
from pathlib import Path


def check(reader):
    requests = [("sample", {}), ("gallery", {"chat": "all"}), ("close", {})]
    payload = "".join(json.dumps({"action": action, "data": data}) + "\n" for action, data in requests)
    with tempfile.TemporaryDirectory() as scratch:
        # No system Python, project tree or user site packages on the search path.
        result = subprocess.run([reader], input=payload, text=True, stdout=subprocess.PIPE,
                                check=True, timeout=90, cwd=scratch,
                                env={"PATH": "/nonexistent", "HOME": scratch, "TMPDIR": scratch,
                                     "LANG": "en_US.UTF-8"})
    opened, media, closed = (json.loads(line)["value"] for line in result.stdout.splitlines())
    if not (opened["demo"] and len(opened["chats"]) == 14 and closed):
        raise RuntimeError("The packaged reader could not open the sample library")
    if {item["name"] for item in media["items"]} != {"Cabin.png", "Night.mp4", "Sunset.mp4"}:
        raise RuntimeError("The packaged reader is missing demo media")
    print("Verified the standalone reader with 14 fictional chats and 3 media items.")


def notices(folder):
    folder.mkdir()
    (folder / "Runtime.txt").write_text(
        f"Threadline includes Python {sys.version.split()[0]} and selected standard library modules.\n"
        "PyInstaller bundles the unmodified interpreter with Threadline's local reader.\n"
        "The Python runtime includes OpenSSL 3 (Apache 2.0) and Zstandard (BSD).\n"
    )
    for name in ("OpenSSL", "zstd"):
        shutil.copyfile(Path(__file__).with_name("licenses") / name, folder / (name + ".txt"))
    shutil.copyfile(Path(sysconfig.get_path("stdlib")) / "LICENSE.txt", folder / "Python.txt")
    installer = distribution("pyinstaller")
    notice = next(p for p in installer.files if str(p).endswith(".dist-info/licenses/COPYING.txt"))
    shutil.copyfile(installer.locate_file(notice), folder / "PyInstaller.txt")


if __name__ == "__main__":
    bundle = Path(sys.argv[1]).resolve()
    check(bundle / "Helpers" / "ThreadlineReader")
    notices(bundle / "Resources" / "Licenses")
