"""Fail publication if notices are missing, altered or base weights are bundled."""
import sys
import tarfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
FILES = [
    "turna_slots/NOTICE", "turna_slots/ACCEPTABLE_USE.md", "turna_slots/PRIVACY.md",
    "turna_slots/bilge-files.json", "turna_slots/playground.html", "turna_policy.py",
    "turna_slots/third_party/bilge/LICENSE", "turna_slots/third_party/bilge/NOTICE",
    "turna_slots/third_party/bilge/TRADEMARK.md",
]
WEIGHTS = {"turna_slots/"+name+".safetensors" for name in ("heads","schema","schema10k")}


def verify(files, metadata):
    for path in FILES + sorted(WEIGHTS):
        if files.get(path) != (ROOT/path).read_bytes():
            raise ValueError(f"Missing or modified file: {path}")
    if {p for p in files if p.endswith((".safetensors",".bin",".pt",".pth"))} != WEIGHTS:
        raise ValueError("Unexpected model or cache")
    if "[Bilge ile geliştirilmiştir](https://bilge.gov.tr/license)".encode() not in files[metadata]:
        raise ValueError("Missing attribution")


def check(directory):
    wheel, = directory.glob("*.whl")
    source, = directory.glob("*.tar.gz")
    with zipfile.ZipFile(wheel) as z:
        metadata, = [n for n in z.namelist() if n.endswith(".dist-info/METADATA")]
        verify({n:z.read(n) for n in z.namelist()}, metadata)
    with tarfile.open(source) as t:
        verify({m.name.split("/",1)[1]:t.extractfile(m).read() for m in t if m.isfile()}, "PKG-INFO")
    print("Verified notices, attribution and task weights in", wheel.name, source.name)


if __name__ == "__main__":
    check(Path(sys.argv[1]))
