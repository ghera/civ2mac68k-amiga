#!/usr/bin/env python3
"""Make the files the Amiga port needs from the player's own Mac CD (DISTRIBUTION.md).

The CD image is either raw (2352-byte sectors, a `.bin` with its `.cue`) or cooked (2048-byte
sectors: `.iso`, `.toast`, `.img`). Its Apple partition map holds one HFS volume, which is read
with machfs. Into `--to` (default: `Civ2/` next to this script) go:

* `CD/` - the CD's `Civilization II Files` and the application's folder, each file's data fork
  as the file and its resource fork as `<name>.rsrc` (what the program's File Manager reads),
  without the QuickTime movies (SKIP);
* the flat image and its tables (`civ2-68k-*`), built from the application's resource fork by
  `scripts/build-flat-image.py --packed`.

The Mac's fonts the game lays its dialogs out with (`civ2-fonts`) come in the Amiga archive.

Nothing is sent anywhere, and nothing but `--to` is written.

Requires: Python 3.9+, pip install machfs capstone
Usage: python prepare.py IMAGE [--to DIR]
"""

import argparse
import hashlib
import struct
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
RAW, COOKED, BLOCK = 2352, 2048, 512
APPLICATION = "Civilization II for 68K"
KNOWN = "6f90df7efb4d10b961c44c34db624b399430869f"	# SHA-1 of the application's resource fork, the code
KEEP = ("Civilization II Files", APPLICATION)	# the CD's folders the program reads
SKIP = ("Civilization II Files/Civ2/Video", "Civilization II Files/Civ2/Kings")	# QuickTime movies (380 MB): the
										# port has no QuickTime, and the game runs without them


def cue_end(image):
    """The data track's length in sectors, from the .cue sheet: where the next track starts."""
    cue = image.with_suffix(".cue")
    if not cue.is_file():
        return image.stat().st_size // RAW
    starts = []
    for line in cue.read_text(errors="replace").splitlines():
        if line.strip().startswith("INDEX 00"):
            minutes, seconds, frames = (int(part) for part in line.split()[-1].split(":"))
            starts.append((minutes * 60 + seconds) * 75 + frames)
    return min(starts) if starts else image.stat().st_size // RAW


def volume_bytes(image):
    """The CD's user data, 2048 bytes a sector, whichever way the image was made."""
    data = image.read_bytes()
    if data[BLOCK:BLOCK + 2] == b"PM" or data[:2] == b"ER":	# cooked: the partition map at once
        return data
    sync = b"\x00" + b"\xff" * 10 + b"\x00"
    if data[:12] != sync:
        raise SystemExit(f"{image}: neither a raw CD image (no sync bytes) nor a cooked one (no partition map)")
    sectors = cue_end(image)
    out = bytearray()
    for lba in range(sectors):
        sector = data[lba * RAW:(lba + 1) * RAW]
        if len(sector) < RAW or sector[15] != 1:
            break		# the end of the data track, or not MODE1
        out += sector[16:16 + COOKED]
    return bytes(out)


def hfs_partition(volume):
    count = struct.unpack(">I", volume[BLOCK + 4:BLOCK + 8])[0]
    for index in range(1, count + 1):
        entry = volume[index * BLOCK:(index + 1) * BLOCK]
        start, size = struct.unpack(">II", entry[8:16])
        if entry[48:80].split(b"\0")[0] == b"Apple_HFS":
            return start * BLOCK, size * BLOCK
    raise SystemExit("no Apple_HFS partition on the CD")


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("image", type=Path)
    parser.add_argument("--to", type=Path, default=HERE / "Civ2")
    args = parser.parse_args()
    try:
        import machfs
    except ImportError:
        raise SystemExit("machfs is missing: pip install machfs capstone")

    volume = volume_bytes(args.image)
    offset, length = hfs_partition(volume)
    hfs = machfs.Volume()
    hfs.read(volume[offset:offset + length])
    cd = args.to / "CD"
    files = written = 0

    def walk(folder, path):
        nonlocal files, written
        for name, item in folder.items():
            if name.startswith("Icon\r"):
                continue
            target = path / name.replace("/", ":")
            if any(target.relative_to(cd).as_posix().startswith(skip) for skip in SKIP):
                continue
            if isinstance(item, machfs.Folder):
                walk(item, target)
                continue
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(item.data)
            if item.rsrc:
                target.with_name(target.name + ".rsrc").write_bytes(item.rsrc)
            files += 1
            written += len(item.data) + len(item.rsrc)

    for name in KEEP:
        if name not in hfs:
            raise SystemExit(f"the CD has no '{name}': is it the MacSoft Civilization II CD (1997)?")
        walk(hfs[name], cd / name)
    print(f"CD: {files} files, {written} bytes, in {cd}")

    rsrc = cd / APPLICATION / "Civilization II.rsrc"
    if hashlib.sha1(rsrc.read_bytes()).hexdigest() != KNOWN:
        print("WARNING: this is not the application the port was made for (MacSoft/WizardWorks 1997, 68k, 1.0);"
              " the port will probably not run it")
    subprocess.run([sys.executable, str(HERE / "scripts" / "build-flat-image.py"), "--packed",
                    "--rsrc", str(rsrc), "--to", str(args.to)], check=True)
    for extra in list(args.to.glob("civ2-68k-analysis.*")) + [args.to / f"civ2-68k{end}" for end in (".elf", ".sym", "-slots.csv", "-traps.csv")]:
        extra.unlink(missing_ok=True)		# the builder's files for an analyser: the program reads none
    print(f"ready: {args.to}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
