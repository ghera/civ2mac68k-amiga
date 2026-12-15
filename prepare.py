#!/usr/bin/env python3
"""Make the files the Amiga port needs from the player's own Mac CD (DISTRIBUTION.md).

The CD image is either raw (2352-byte sectors, a `.bin` with its `.cue`) or cooked (2048-byte
sectors: `.iso`, `.toast`, `.img`). Its Apple partition map holds one HFS volume, which is read
with machfs. Into `--to` (default: `Civ2/` next to this script) go:

* `CD/` - the CD's `Civilization II Files` and the application's folder, each file's data fork
  as the file and its resource fork as `<name>.rsrc` (what the program's File Manager reads),
  without the QuickTime movies (SKIP);
* `Movies/` - the 59 original QuickTime files from `Video` and `Kings` together in one folder
  (379 MB), each MOV's data fork copied unchanged;
* the flat image and its tables (`civ2-68k-*`), built from the application's resource fork by
  `scripts/build-flat-image.py --packed`;
* `Music/` - the CD's audio tracks, the game's music, as 8-bit AIFF (from a raw image only).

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
VOLUME_BLOCK = 4096	# the music's frames a Paula volume holds for: sound.c's buffer (BUF)
APPLICATION = "Civilization II for 68K"
KNOWN = "6f90df7efb4d10b961c44c34db624b399430869f"	# SHA-1 of the application's resource fork, the code
KEEP = ("Civilization II Files", APPLICATION)	# the CD's folders the program reads
SKIP = ("Civilization II Files/Civ2/Video", "Civilization II Files/Civ2/Kings")	# the QuickTime movies, into
										# Movies/ instead (movies())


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


def cue_tracks(image):
    """Each audio track's first and last sector + 1, from the .cue sheet: its INDEX 01 to the
    next track's INDEX 00 (the pregap left out), the last to the image's end."""
    tracks, number, audio = [], 0, False
    for line in image.with_suffix(".cue").read_text(errors="replace").splitlines():
        words = line.split()
        if words[:1] == ["TRACK"]:
            number, audio = int(words[1]), words[2] == "AUDIO"
        elif words[:1] == ["INDEX"]:
            minutes, seconds, frames = (int(part) for part in words[2].split(":"))
            at = (minutes * 60 + seconds) * 75 + frames
            if words[1] == "00" and tracks and tracks[-1][2] is None:
                tracks[-1][2] = at
            if words[1] == "01" and audio:
                if tracks and tracks[-1][2] is None:
                    tracks[-1][2] = at
                tracks.append([number, at, None])
    if tracks:
        tracks[-1][2] = image.stat().st_size // RAW
    return tracks


def music(image, to):
    """The CD's audio tracks (2-10, the game's music: docs/wiki/cd-music.md) as 8-bit stereo AIFF
    at 22050 Hz, what Paula plays: `to/TRACKnn.AIFF`. Halved with a [1 3 3 1] filter, each block
    of VOLUME_BLOCK frames as loud as it fits with its Paula volume in an APPL chunk, dithered
    (triangular, a fixed seed, so the same CD always gives the same files). Only a raw image
    with its .cue has the audio; 0 files otherwise."""
    import random
    from array import array
    with image.open("rb") as raw:
        if not image.with_suffix(".cue").is_file() or raw.read(12) != b"\x00" + b"\xff" * 10 + b"\x00":
            return 0
    noise = random.Random(2)
    first = [noise.randrange(2048) for _ in range(65536)]
    second = [noise.randrange(2048) for _ in range(65521)]
    rate = 22050
    to.mkdir(parents=True, exist_ok=True)
    count = 0
    with image.open("rb") as raw:
        for number, start, end in cue_tracks(image):
            raw.seek(start * RAW)
            samples = array("h", raw.read((end - start) * RAW))	# 16-bit little-endian, L R L R
            if sys.byteorder == "big":
                samples.byteswap()
            frames = len(samples) // 4			# frames out: half the CD's
            out = bytearray(2 * frames)
            # x[2n-1] + 3 x[2n] + 3 x[2n+1] + x[2n+2]: the [1 3 3 1] filter, 8 times the level
            filtered = []
            for side in (0, 1):
                x = samples[side::2].tolist()
                x.append(x[-1])
                even, odd = x[0:2 * frames + 1:2], x[1:2 * frames:2]
                filtered.append(list(map(lambda before, here, next_, after: before + 3 * (here + next_) + after,
                                         [odd[0]] + odd[:-1], even[:frames], odd, even[1:frames + 1])))
            # The music is quiet (most tracks -22 to -27 dBFS), so at 8 bits the steps were heard
            # as a hiss. Each block of VOLUME_BLOCK frames (sound.c's buffer) is stored 64/v times
            # louder, with v the least Paula volume (1-64) its peak allows, and played at v: the
            # level is the CD's and the steps are 64/v times smaller.
            volumes = bytearray()
            for at in range(0, frames, VOLUME_BLOCK):
                peak = max(max(map(abs, side[at:at + VOLUME_BLOCK])) for side in filtered)
                volumes.append(min(64, max(1, -(-peak * 64 // (127 * 2048)))))
            gain = [v for v in volumes for _ in range(VOLUME_BLOCK)][:frames]
            dither = (first * (frames // len(first) + 1))[:frames], (second * (frames // len(second) + 1))[:frames]
            for side in (0, 1):
                # y 64/v, then / 8 / 256 to 8 bits (/ 2048); the dither is two uniforms of one
                # step (2048), - 2048 centres it and + 1024 rounds
                out[side::2] = bytes(map(
                    lambda y, v, a, b: min(127, max(-128, (y * 64 + (a + b - 1024) * v) // (2048 * v))) & 0xFF,
                    filtered[side], gain, *dither))
            name = to / f"TRACK{number:02d}.AIFF"
            exponent = 16383 + rate.bit_length() - 1	# the rate as an 80-bit extended
            comm = struct.pack(">hIhH", 2, frames, 8, exponent) + struct.pack(">Q", rate << (64 - rate.bit_length()))
            appl = b"CIV2" + struct.pack(">I", VOLUME_BLOCK) + volumes	# signature, block frames, volumes
            body = b"AIFF" + b"COMM" + struct.pack(">I", len(comm)) + comm \
                + b"APPL" + struct.pack(">I", len(appl)) + appl + b"\0" * (len(appl) & 1) \
                + b"SSND" + struct.pack(">III", len(out) + 8, 0, 0) + out
            name.write_bytes(b"FORM" + struct.pack(">I", len(body)) + body)
            count += 1
            print(f"music: track {number}, {frames / rate:.0f} s, {name}")
    return count


def movies(hfs, to):
    """The CD's QuickTime movies, `Video`'s and `Kings`' (the heralds), into `to` side by side,
    each MOV's data fork as it is: the program finds `:civ2:video:` and `:civ2:kings:` there
    (project/src/files.c). The number written."""
    found = {}
    for skip in SKIP:
        folder = hfs
        for name in skip.split("/"):
            folder = folder[name]
        for name, item in folder.items():
            if not name.upper().endswith(".MOV") or not hasattr(item, "data"):
                continue
            if not item.data or name.upper() in found:
                raise SystemExit(f"Empty or duplicate CD movie: {name}")
            found[name.upper()] = item.data
    to.mkdir(parents=True, exist_ok=True)
    for name, data in found.items():
        (to / name).write_bytes(data)
    return len(found)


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
    count = movies(hfs, args.to / "Movies")
    print(f"movies: {count} original Mac MOV files in {args.to / 'Movies'}")
    if count != 59:
        print("WARNING: the supported Mac CD contains 59 movies. Check your CD edition and image.")
    if not music(args.image, args.to / "Music"):
        print("no music: the CD's audio tracks are only in a raw image with its .cue (the game plays without)")
    print(f"ready: {args.to}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
