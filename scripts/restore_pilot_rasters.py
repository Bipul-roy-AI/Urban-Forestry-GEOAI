"""Reassemble the two archived pilot GeoTIFFs using only the Python standard library."""
import hashlib
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
RASTERS = (
    "data/raw/naip/naip_2023_context.tif",
    "data/raw/lidar/ndvi_naip_1m.tif",
)


def restore(target):
    parts = target.with_name(target.name + ".parts")
    expected = (parts / "sha256.txt").read_text().split()[0]
    if target.exists():
        with target.open("rb") as src:
            if hashlib.file_digest(src, "sha256").hexdigest() != expected:
                raise ValueError(f"{target} already exists with different content")
        return
    with TemporaryDirectory(dir=target.parent) as scratch:
        temp = Path(scratch) / target.name
        digest = hashlib.sha256()
        with temp.open("wb") as out:
            for part in sorted(parts.glob("[0-9][0-9][0-9]")):
                chunk = part.read_bytes()
                out.write(chunk)
                digest.update(chunk)
        if digest.hexdigest() != expected:
            raise ValueError(f"Incomplete or corrupt raster parts in {parts}")
        temp.replace(target)



if __name__ == "__main__":
    for relative in RASTERS:
        restore(ROOT / relative)
        print(f"Verified {relative}")
