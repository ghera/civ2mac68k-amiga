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
* `Music/` - the CD's audio tracks, the game's music, as 8-bit AIFF (from a raw image only);
  with an add-on CD image (Conflicts in Civilization or Fantastic Worlds) its tracks 2 to 18
  or 24 instead, and the add-on's Pick Music lists are added to `GAME.TXT`, `GAME.FRE` and
  `GAME.GER` (docs/wiki/cd-music.md).

The Mac's fonts the game lays its dialogs out with (`civ2-fonts`) come in the Amiga archive.

Nothing is sent anywhere, and nothing but `--to` is written.

Requires: Python 3.9+, pip install machfs capstone
Usage: python prepare.py IMAGE [ADDON] [--to DIR]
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


def cue_of(image):
    """The image's .cue sheet beside it, whatever the case of its name."""
    if image.suffix.lower() == ".cue":
        return image
    for other in image.parent.iterdir():
        if other.stem.lower() == image.stem.lower() and other.suffix.lower() == ".cue":
            return other
    return None


def cue_end(image):
    """The data track's length in sectors, from the .cue sheet: where the next track starts."""
    cue = cue_of(image)
    if not cue:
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
    next track's INDEX 00 (the pregap left out), the last to the image's end. The sheets write
    INDEX 01 or INDEX 1, the add-on CDs' with either."""
    cue = cue_of(image)
    tracks, number, audio = [], 0, False
    if not cue:
        return tracks
    for line in cue.read_text(errors="replace").splitlines():
        words = line.split()
        if words[:1] == ["TRACK"]:
            number, audio = int(words[1]), words[2] == "AUDIO"
        elif words[:1] == ["INDEX"]:
            minutes, seconds, frames = (int(part) for part in words[2].split(":"))
            at = (minutes * 60 + seconds) * 75 + frames
            if words[1] in ("0", "00") and tracks and tracks[-1][2] is None:
                tracks[-1][2] = at
            if words[1] in ("1", "01") and audio:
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
        if not cue_of(image) or raw.read(12) != b"\x00" + b"\xff" * 10 + b"\x00":
            return 0
    noise = random.Random(2)
    first = [noise.randrange(2048) for _ in range(65536)]
    second = [noise.randrange(2048) for _ in range(65521)]
    rate = 22050
    to.mkdir(parents=True, exist_ok=True)
    for old in to.glob("TRACK*.AIFF"):		# one set in the folder
        old.unlink()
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


LITLEN = [11,124,8,7,28,7,188,13,76,4,10,8,12,10,12,10,8,23,8,9,7,6,7,8,7,6,55,8,23,24,12,11,7,9,
          11,12,6,7,22,5,7,24,6,11,9,6,7,22,7,11,38,7,9,8,25,11,8,11,9,12,8,12,5,38,5,38,5,11,7,5,6,
          21,6,10,53,8,7,24,10,27,44,253,253,253,252,252,252,13,12,45,12,45,12,61,12,45,44,173]
LENLEN = [2,35,36,53,38,23]
DISTLEN = [2,20,53,230,247,151,248]
LBASE = [3,2,4,5,6,7,8,9,10,12,16,24,40,72,136,264]
LEXTRA = [0,0,0,0,0,0,0,0,1,2,3,4,5,6,7,8]


def blast(data):
    """A PKWARE DCL Implode stream (InstallShield 3's DATA.Z members): Mark Adler's blast, ported."""
    def table(reps):
        lengths = []
        for rep in reps:
            lengths.extend([rep & 15] * ((rep >> 4) + 1))
        count = [0] * 15
        for length in lengths:
            count[length] += 1
        offsets = [0] * 14
        for length in range(1, 13):
            offsets[length + 1] = offsets[length] + count[length]
        symbols = [0] * len(lengths)
        for symbol, length in enumerate(lengths):
            if length:
                symbols[offsets[length]] = symbol
                offsets[length] += 1
        return count, symbols

    litcode, lencode, distcode = table(LITLEN), table(LENLEN), table(DISTLEN)
    pos = bitbuf = bitcnt = 0

    def bits(need):
        nonlocal pos, bitbuf, bitcnt
        value = bitbuf
        while bitcnt < need:
            if pos >= len(data):
                raise ValueError("blast: out of input")
            value |= data[pos] << bitcnt
            pos += 1
            bitcnt += 8
        bitbuf = value >> need
        bitcnt -= need
        return value & ((1 << need) - 1)

    def decode(code_table):
        nonlocal pos, bitbuf, bitcnt
        count, symbols = code_table
        code = first = index = 0
        length = 1
        next_code = 1
        left = bitcnt
        buffer = bitbuf
        while True:
            while left:
                left -= 1
                code |= (buffer & 1) ^ 1
                buffer >>= 1
                number = count[next_code]
                next_code += 1
                if code < first + number:
                    bitbuf = buffer
                    bitcnt = (bitcnt - length) & 7
                    return symbols[index + code - first]
                index += number
                first = (first + number) << 1
                code <<= 1
                length += 1
            left = 14 - length
            if left == 0:
                raise ValueError("blast: bad code")
            if pos >= len(data):
                raise ValueError("blast: out of input")
            buffer = data[pos]
            pos += 1
            left = min(left, 8)

    out = bytearray()
    literal = bits(8)
    dict_bits = bits(8)
    if literal > 1 or dict_bits < 4 or dict_bits > 6:
        raise ValueError("blast: bad header")
    while True:
        if bits(1):
            symbol = decode(lencode)
            length = LBASE[symbol] + bits(LEXTRA[symbol])
            if length == 519:
                break
            symbol = 2 if length == 2 else dict_bits
            distance = (decode(distcode) << symbol) + bits(symbol) + 1
            if distance > len(out):
                raise ValueError("blast: distance too far")
            for _ in range(length):
                out.append(out[-distance])
        else:
            out.append(decode(litcode) if literal else bits(8))
    return bytes(out)


def iso_file(image, wanted):
    """A root-level file of the CD's ISO 9660 data track (the Windows add-on CDs' DATA.Z):
    the raw 2352-byte MODE1 image or a cooked 2048-byte one; None without it."""
    with image.open("rb") as file:
        sync = file.read(12) == b"\x00" + b"\xff" * 10 + b"\x00"
        stride, header = (RAW, 16) if sync else (COOKED, 0)

        def sector(lba):
            file.seek(lba * stride + header)
            return file.read(COOKED)

        pvd = sector(16)
        if pvd[1:6] != b"CD001":
            return None
        record = pvd[156:156 + 1 + pvd[156] + 1]
        lba, size = struct.unpack_from("<II", record, 2)
        directory = bytearray()
        for at in range(0, size, COOKED):
            directory += sector(lba + at // COOKED)
        pos = 0
        while pos + 33 < len(directory):
            length = directory[pos]
            if not length:
                pos = (pos // COOKED + 1) * COOKED
                continue
            entry = directory[pos:pos + length]
            name = bytes(entry[33:33 + entry[32]]).split(b";")[0]
            if name.upper() == wanted.upper().encode() and not (entry[25] & 2):
                lba, size = struct.unpack_from("<II", entry, 2)
                out = bytearray()
                for at in range(0, size, COOKED):
                    out += sector(lba + at // COOKED)
                return bytes(out[:size])
            pos += length
    return None


def addon_gametxt(image):
    """The add-on CD's own GAME.TXT: the InstallShield 3 Z archive (DATA.Z) on its data track,
    with GAME.TXT stored or PKWARE-compressed. None when the CD has no such archive."""
    archive = iso_file(image, "DATA.Z")
    if not archive or len(archive) < 64:
        return None
    try:
        header = struct.unpack_from("<IIHHHIIIIBBBIIIIH", archive, 0)
        size, toc, dirs = header[6], header[14], header[16]
        if not 0 < toc < size <= len(archive):
            return None
        return archive_gametxt(archive[:size], toc, dirs)
    except (struct.error, ValueError):
        return None


def archive_gametxt(archive, toc, dirs):
    """GAME.TXT at the archive's root, or None when the archive is another InstallShield one."""
    pos = toc
    directories = []
    for _ in range(dirs):
        files, chunk = struct.unpack_from("<HH", archive, pos)
        length = struct.unpack_from("<H", archive, pos + 4)[0]
        name = archive[pos + 6:pos + 6 + length].decode("latin-1")
        if chunk < length + 6:
            return None
        pos += chunk
        directories.append((name, files))
    for name, files in directories:
        for _ in range(files):
            _, _, usize, csize, offset, _, _, chunk, attrib, _, _, _ = \
                struct.unpack_from("<BHIIIIIHBBBB", archive, pos)
            length = archive[pos + 29]
            filename = archive[pos + 30:pos + 30 + length].decode("latin-1")
            if chunk < length + 30:
                return None
            pos += chunk
            if name == "" and filename.upper() == "GAME.TXT":
                payload = archive[offset:offset + csize]
                text = payload if attrib & 0x10 else blast(payload)
                return text if len(text) == usize else None
    return None


def pick_sections(text):
    """The @PICKMUSICSCENARIO and @PICKMUSICFANWORLDS sections as the add-on's GAME.TXT has them."""
    directives = (b"@width", b"@title", b"@options", b"@columns", b"@height")
    found = {}
    lines = text.splitlines(True)
    at = 0
    while at < len(lines):
        key = lines[at].strip()
        if key in (b"@PICKMUSICSCENARIO", b"@PICKMUSICFANWORLDS"):
            end = at + 1
            while end < len(lines):
                line = lines[end]
                if line.startswith(b"@") and not any(
                        line.startswith(d) and line[len(d):len(d) + 1] in (b"=", b"\r", b"\n")
                        for d in directives):
                    break
                end += 1
            found[key] = b"".join(lines[at:end]).rstrip() + b"\r\n"
            at = end
        else:
            at += 1
    return found


def add_lists(folder, sections):
    """Add the sections to the player's GAME.TXT and its French and German files, which have
    no translation of them: the text is the add-on CD's own, never ours. The file's last
    `@;` line stays last."""
    for name in ("GAME.TXT", "GAME.FRE", "GAME.GER"):
        path = folder / name
        if not path.is_file() or not sections:
            continue
        data = path.read_bytes()
        end = data.rfind(b"\r\n@;")
        body, tail = (data[:end + 2], data[end + 2:]) if end >= 0 else (data, b"")
        if not body.endswith(b"\n"):
            body += b"\r\n"
        added = False
        for key, section in sections.items():
            if key not in body:
                body += (b"\r\n" if added else b"") + section
                added = True
        if tail:
            body += (b"\r\n" if added else b"") + tail
        path.write_bytes(body)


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
    parser.add_argument("addon", type=Path, nargs="?", default=None,
                        help="a Conflicts in Civilization (18 tracks) or Fantastic Worlds (24 tracks) "
                             "CD image: its audio tracks and Pick Music lists instead of the Mac CD's")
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
    addon = args.addon
    if addon:
        tracks = cue_tracks(addon)
        if not tracks or tracks[-1][0] not in (18, 24):
            print(f"warning: {addon} is not a Conflicts (18 tracks) or Fantastic Worlds (24 tracks) CD; ignored")
            addon = None
    source = addon or args.image
    if not music(source, args.to / "Music"):
        print("no music: the CD's audio tracks are only in a raw image with its .cue (the game plays without)")
    if addon:
        text = addon_gametxt(addon)
        sections = pick_sections(text) if text else {}
        if sections:
            add_lists(cd / "Civilization II Files" / "Support", sections)
            print("lists: " + ", ".join(key.decode() for key in sections) + " added from the add-on CD")
        else:
            print("no lists: the add-on CD has no GAME.TXT with Pick Music sections")
    print(f"ready: {args.to}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
