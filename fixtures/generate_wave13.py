#!/usr/bin/env python3
"""Generate Wave 13 fixtures: fonts, ELF, ICS, EML, MBOX, AVI, AAC, hex, Arrow ZSTD."""

from __future__ import annotations

import struct
import subprocess
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def write(path: Path, data: bytes) -> None:
    path.write_bytes(data)


def u16(n: int) -> bytes:
    return struct.pack(">H", n & 0xFFFF)


def i16(n: int) -> bytes:
    return struct.pack(">h", n)


def u32(n: int) -> bytes:
    return struct.pack(">I", n & 0xFFFFFFFF)


def pad4(data: bytes) -> bytes:
    return data + b"\x00" * ((4 - (len(data) % 4)) % 4)


def checksum(data: bytes) -> int:
    padded = pad4(data)
    total = 0
    for i in range(0, len(padded), 4):
        total = (total + struct.unpack(">I", padded[i : i + 4])[0]) & 0xFFFFFFFF
    return total


def name_table(records: list[tuple[int, str]]) -> bytes:
    encoded: list[tuple[int, bytes]] = []
    for name_id, text in records:
        encoded.append((name_id, text.encode("utf-16-be")))
    storage = b"".join(item[1] for item in encoded)
    header = u16(0) + u16(len(encoded)) + u16(6 + 12 * len(encoded))
    offset = 0
    recs = b""
    for name_id, blob in encoded:
        recs += u16(3) + u16(1) + u16(0x0409) + u16(name_id) + u16(len(blob)) + u16(offset)
        offset += len(blob)
    return header + recs + storage


def cmap_table() -> bytes:
    # Format 4 covering ASCII 0x20-0x7E mapped to glyph ids 1..
    chars = list(range(0x20, 0x7F))
    seg_count = 2  # one range + 0xFFFF
    start = [0x20, 0xFFFF]
    end = [0x7E, 0xFFFF]
    delta = [(1 - 0x20) & 0xFFFF, 1]
    range_off = [0, 0]
    body = u16(4) + u16(0) + u16(0)  # format, length filled later, language
    body += u16(seg_count * 2) + u16(4) + u16(1) + u16(0)
    body += b"".join(u16(x) for x in end) + u16(0)
    body += b"".join(u16(x) for x in start)
    body += b"".join(u16(x) for x in delta)
    body += b"".join(u16(x) for x in range_off)
    body = body[:2] + u16(len(body)) + body[4:]
    header = u16(0) + u16(1) + u16(3) + u16(1) + u32(12)
    return header + body


def glyf_and_loca(num_glyphs: int) -> tuple[bytes, bytes]:
    glyf = b""
    loca = u16(0)
    for i in range(num_glyphs):
        if i == 0:
            glyph = i16(0) + i16(0) + i16(0) + i16(0) + i16(0)  # empty .notdef-ish
            glyph = i16(1) + i16(50) + i16(0) + i16(400) + i16(700)
            glyph += u16(3) + u16(0)  # 4 points, no instructions
            glyph += bytes([0x01, 0x01, 0x01, 0x01])
            glyph += i16(50) + i16(350) + i16(0) + i16(-350)
            glyph += i16(0) + i16(0) + i16(700) + i16(0)
        else:
            glyph = i16(1) + i16(40) + i16(0) + i16(360) + i16(700)
            glyph += u16(3) + u16(0)
            glyph += bytes([0x01, 0x01, 0x01, 0x01])
            glyph += i16(40) + i16(320) + i16(0) + i16(-320)
            glyph += i16(0) + i16(0) + i16(700) + i16(0)
        glyf += glyph
        loca += u16(len(glyf) // 2)
    return glyf, loca


def build_sfnt(flavor: bytes, family: str, style: str, variable: bool = False) -> bytes:
    num_glyphs = 96
    glyf, loca = glyf_and_loca(num_glyphs)
    tables: dict[bytes, bytes] = {}
    tables[b"head"] = (
        u32(0x00010000)
        + u32(0x00010000)
        + u32(0)
        + u32(0x5F0F3CF5)
        + u16(0)
        + u16(1000)
        + u32(0)
        + u32(0)
        + u32(0)
        + u32(0)
        + i16(0)
        + i16(0)
        + i16(800)
        + i16(800)
        + u16(0)
        + u16(8)
        + i16(2)
        + i16(0)
        + i16(0)
    )
    tables[b"hhea"] = (
        u32(0x00010000)
        + i16(800)
        + i16(-200)
        + i16(0)
        + u16(800)
        + i16(0)
        + i16(0)
        + i16(800)
        + i16(1)
        + i16(0)
        + i16(0)
        + i16(0)
        + i16(0)
        + i16(0)
        + i16(0)
        + i16(0)
        + u16(num_glyphs)
    )
    tables[b"maxp"] = u32(0x00010000) + u16(num_glyphs) + b"\x00" * 26
    os2 = bytearray(96)
    struct.pack_into(">H", os2, 0, 4)
    struct.pack_into(">h", os2, 2, 500)
    struct.pack_into(">H", os2, 4, 400)
    struct.pack_into(">H", os2, 6, 5)
    struct.pack_into(">H", os2, 62, 0x0040)
    struct.pack_into(">H", os2, 64, 0x20)
    struct.pack_into(">H", os2, 66, 0x7E)
    struct.pack_into(">h", os2, 68, 800)
    struct.pack_into(">h", os2, 70, -200)
    struct.pack_into(">h", os2, 72, 0)
    struct.pack_into(">H", os2, 74, 800)
    struct.pack_into(">H", os2, 76, 200)
    tables[b"OS/2"] = bytes(os2)
    tables[b"hmtx"] = b"".join(u16(600) + i16(40) for _ in range(num_glyphs))
    tables[b"cmap"] = cmap_table()
    tables[b"loca"] = loca
    tables[b"glyf"] = glyf
    tables[b"name"] = name_table(
        [
            (1, family),
            (2, style),
            (4, f"{family} {style}"),
            (5, "Version 1.000"),
            (8, "Drishti"),
            (9, "Wave 13"),
            (13, "MIT License"),
            (14, "https://opensource.org/licenses/MIT"),
        ]
    )
    tables[b"post"] = u32(0x00030000) + u32(0) + i16(-100) + i16(50) + u32(0) + u32(0) + u32(0) + u32(0) + u32(0)
    if variable:
        # fvar: one wght axis
        fvar = u16(1) + u16(0) + u16(16) + u16(2) + u16(1) + u16(20) + u16(0) + u16(0)
        fvar += b"wght" + u32(100 << 16) + u32(400 << 16) + u32(900 << 16) + u16(0) + u16(256)
        tables[b"fvar"] = fvar
    tags = sorted(tables)
    num = len(tags)
    offset = 12 + 16 * num
    records = b""
    blobs = b""
    for tag in tags:
        data = tables[tag]
        records += tag + u32(checksum(data)) + u32(offset) + u32(len(data))
        padded = pad4(data)
        blobs += padded
        offset += len(padded)
    header = flavor + u16(num) + u16(128) + u16(3) + u16(num * 16 - 128)
    return header + records + blobs


def wrap_woff(sfnt: bytes) -> bytes:
    flavor = sfnt[0:4]
    num = struct.unpack(">H", sfnt[4:6])[0]
    entries = []
    for i in range(num):
        rec = sfnt[12 + i * 16 : 28 + i * 16]
        tag, _cs, off, length = struct.unpack(">4sIII", rec)
        raw = sfnt[off : off + length]
        comp = zlib.compress(raw, 9)
        payload = comp if len(comp) < len(raw) else raw
        entries.append((tag, payload, len(raw), _cs))
    header_len = 44
    dir_len = 20 * num
    offset = header_len + dir_len
    directory = b""
    body = b""
    for tag, payload, orig, cs in entries:
        directory += tag + u32(offset) + u32(len(payload)) + u32(orig) + u32(cs)
        padded = pad4(payload)
        body += padded
        offset += len(padded)
    total = header_len + dir_len + len(body)
    header = b"wOFF" + flavor + u32(total) + u16(num) + u16(0) + u32(len(sfnt))
    header += u16(1) + u16(0) + u32(0) + u32(0) + u32(0) + u32(0) + u32(0)
    return header + directory + body


def wrap_woff2_header(sfnt: bytes) -> bytes:
    flavor = sfnt[0:4]
    num = struct.unpack(">H", sfnt[4:6])[0]
    # Header only plus a dummy compressed directory so detection works.
    header = b"wOF2" + flavor + u32(48 + 16) + u16(num) + u16(0)
    header += u32(len(sfnt)) + u32(16) + u16(1) + u16(0)
    header += u32(0) + u32(0) + u32(0) + u32(0) + u32(0) + u32(0)
    return header + b"\x00" * 16


def rebase_sfnt(font: bytes, base: int) -> bytes:
    data = bytearray(font)
    num = struct.unpack(">H", data[4:6])[0]
    for i in range(num):
        rec = 12 + i * 16
        off = struct.unpack(">I", data[rec + 8 : rec + 12])[0]
        data[rec + 8 : rec + 12] = u32(off + base)
    return bytes(data)


def wrap_ttc(fonts: list[bytes]) -> bytes:
    header = b"ttcf" + u32(0x00010000) + u32(len(fonts))
    offset = 12 + 4 * len(fonts)
    offsets = b""
    body = b""
    for font in fonts:
        offsets += u32(offset)
        rebased = rebase_sfnt(font, offset)
        body += rebased
        offset += len(rebased)
    return header + offsets + body


def write_fonts() -> None:
    ttf = build_sfnt(b"\x00\x01\x00\x00", "Drishti Sans", "Regular")
    bold = build_sfnt(b"\x00\x01\x00\x00", "Drishti Sans", "Bold")
    otf = build_sfnt(b"OTTO", "Drishti Sans", "Regular")
    var = build_sfnt(b"\x00\x01\x00\x00", "Drishti Sans", "Regular", variable=True)
    write(ROOT / "sample.ttf", ttf)
    write(ROOT / "sample.otf", otf)
    write(ROOT / "sample.ttc", wrap_ttc([ttf, bold]))
    write(ROOT / "sample.woff", wrap_woff(ttf))
    write(ROOT / "sample.woff2", wrap_woff2_header(ttf))
    write(ROOT / "sample_var.ttf", var)
    write(ROOT / "truncated.ttf", ttf[:20])
    write(ROOT / "corrupt.ttf", b"\x00\x01\x00\x00" + b"\xff" * 12)
    write(ROOT / "truncated.woff", b"wOFF" + ttf[:8])
    write(ROOT / "truncated.woff2", b"wOF2" + b"\x00" * 8)


def elf64(dynamic: bool = True) -> bytes:
    # Minimal ELF64 LE executable with a note build-id, interpreter, and optional dynamic.
    ehdr_size = 64
    phdr_size = 56
    shdr_size = 64
    interp = b"/lib64/ld-linux-x86-64.so.2\x00"
    build_id = bytes.fromhex("0123456789abcdef0123456789abcdef01234567")
    def le32(n: int) -> bytes:
        return struct.pack("<I", n)

    def le16(n: int) -> bytes:
        return struct.pack("<H", n)

    def le64(n: int) -> bytes:
        return struct.pack("<Q", n)

    note = le32(4) + le32(len(build_id)) + le32(3) + b"GNU\x00" + build_id
    dynstr = b"\x00libc.so.6\x00"
    dyn = b""
    if dynamic:
        dyn += le64(1) + le64(1)  # DT_NEEDED, offset 1
        dyn += le64(0) + le64(0)
    shstr = b"\x00.interp\x00.note.gnu.build-id\x00.dynstr\x00.dynamic\x00.shstrtab\x00"
    # layout
    phnum = 4 if dynamic else 3
    shnum = 6 if dynamic else 4
    off = ehdr_size + phdr_size * phnum
    interp_off = off
    off += len(interp)
    note_off = off
    off += len(note)
    dynstr_off = off
    off += len(dynstr)
    dyn_off = off
    off += len(dyn)
    shstr_off = off
    off += len(shstr)
    shoff = (off + 7) & ~7
    ident = b"\x7fELF" + bytes([2, 1, 1, 0]) + b"\x00" * 8
    ehdr = ident + le16(2) + le16(62) + le32(1) + le64(0x401000) + le64(ehdr_size) + le64(shoff)
    ehdr += le32(0) + le16(ehdr_size) + le16(phdr_size) + le16(phnum) + le16(shdr_size) + le16(shnum) + le16(shnum - 1)

    def phdr(typ: int, flags: int, offset: int, vaddr: int, filesz: int, memsz: int, align: int) -> bytes:
        return le32(typ) + le32(flags) + le64(offset) + le64(vaddr) + le64(vaddr) + le64(filesz) + le64(memsz) + le64(align)

    phdrs = phdr(6, 4, ehdr_size, 0x400000 + ehdr_size, phdr_size * phnum, phdr_size * phnum, 8)  # PT_PHDR
    phdrs += phdr(3, 4, interp_off, 0x400000 + interp_off, len(interp), len(interp), 1)  # PT_INTERP
    phdrs += phdr(1, 5, 0, 0x400000, shoff, shoff, 0x1000)  # PT_LOAD
    if dynamic:
        phdrs += phdr(2, 6, dyn_off, 0x400000 + dyn_off, len(dyn), len(dyn), 8)  # PT_DYNAMIC

    def shdr(name: int, typ: int, flags: int, addr: int, offset: int, size: int, link: int = 0, entsize: int = 0) -> bytes:
        return le32(name) + le32(typ) + le64(flags) + le64(addr) + le64(offset) + le64(size) + le32(link) + le32(0) + le64(1) + le64(entsize)

    shdrs = shdr(0, 0, 0, 0, 0, 0)
    shdrs += shdr(1, 1, 2, 0x400000 + interp_off, interp_off, len(interp))  # .interp
    shdrs += shdr(9, 7, 2, 0x400000 + note_off, note_off, len(note))  # .note.gnu.build-id
    if dynamic:
        shdrs += shdr(28, 3, 2, 0x400000 + dynstr_off, dynstr_off, len(dynstr))  # .dynstr
        shdrs += shdr(36, 6, 3, 0x400000 + dyn_off, dyn_off, len(dyn), link=3, entsize=16)  # .dynamic
        shdrs += shdr(45, 3, 0, 0, shstr_off, len(shstr))
    else:
        shdrs += shdr(28, 3, 0, 0, shstr_off, len(shstr))
    blob = ehdr + phdrs + interp + note + dynstr + dyn + shstr
    blob += b"\x00" * (shoff - len(blob))
    blob += shdrs
    return blob


def elf32() -> bytes:
    def le32(n: int) -> bytes:
        return struct.pack("<I", n)

    def le16(n: int) -> bytes:
        return struct.pack("<H", n)

    ident = b"\x7fELF" + bytes([1, 1, 1, 0]) + b"\x00" * 8
    ehdr = ident + le16(2) + le16(3) + le32(1) + le32(0x08048000) + le32(52) + le32(0)
    ehdr += le32(0) + le16(52) + le16(32) + le16(1) + le16(40) + le16(0) + le16(0)
    phdr = le32(1) + le32(0) + le32(0x08048000) + le32(0x08048000) + le32(84) + le32(84) + le32(5) + le32(0x1000)
    return ehdr + phdr + b"\x00" * 16


def write_elf() -> None:
    write(ROOT / "sample.elf", elf64(True))
    write(ROOT / "sample32.elf", elf32())
    write(ROOT / "truncated.elf", b"\x7fELF" + b"\x02\x01")
    write(ROOT / "corrupt.elf", b"\x7fELF" + b"\x09" * 20)
    write(ROOT / "sample.bin", bytes(range(256)) + b"Drishti hex dump fixture\n")


ICS = """BEGIN:VCALENDAR
VERSION:2.0
PRODID:-//Drishti//Wave 13//EN
CALSCALE:GREGORIAN
BEGIN:VTIMEZONE
TZID:America/New_York
BEGIN:STANDARD
DTSTART:19701101T020000
TZOFFSETFROM:-0400
TZOFFSETTO:-0500
TZNAME:EST
END:STANDARD
END:VTIMEZONE
BEGIN:VEVENT
UID:wave13-event-1@drishti
DTSTAMP:20260301T120000Z
DTSTART;TZID=America/New_York:20260315T090000
DTEND;TZID=America/New_York:20260315T100000
SUMMARY:Wave 13 standup
LOCATION:Lab 3
RRULE:FREQ=WEEKLY;COUNT=4
DESCRIPTION:Line one
  continued after fold
END:VEVENT
BEGIN:VTODO
UID:wave13-todo-1@drishti
DTSTAMP:20260301T120000Z
DTSTART:20260316T000000Z
DUE:20260320T000000Z
SUMMARY:Write Wave 13 docs
STATUS:NEEDS-ACTION
END:VTODO
END:VCALENDAR
"""

EML = """From: Ada Lovelace <ada@example.com>
To: Alan Turing <alan@example.com>
Cc: Grace Hopper <grace@example.com>
Subject: Wave 13 mail
Date: Sun, 15 Mar 2026 09:00:00 -0400
MIME-Version: 1.0
Content-Type: multipart/mixed; boundary="drishti-wave13"

--drishti-wave13
Content-Type: multipart/alternative; boundary="drishti-alt"

--drishti-alt
Content-Type: text/plain; charset=utf-8
Content-Transfer-Encoding: quoted-printable

Hello from Wave 13.=20
Quoted-printable body with equals=3Dsign.
--drishti-alt
Content-Type: text/html; charset=utf-8
Content-Transfer-Encoding: 7bit

<html><body><p>HTML part shown as text.</p><img src="https://example.com/tracker.png"></body></html>
--drishti-alt--
--drishti-wave13
Content-Type: application/octet-stream; name="notes.bin"
Content-Transfer-Encoding: base64
Content-Disposition: attachment; filename="notes.bin"

RGZpc2h0aSBhdHRhY2htZW50Cg==
--drishti-wave13--
"""

MBOX = """From ada@example.com Sun Mar 15 09:00:00 2026
From: Ada Lovelace <ada@example.com>
To: Alan Turing <alan@example.com>
Subject: First mbox message
Date: Sun, 15 Mar 2026 09:00:00 -0400
Content-Type: text/plain; charset=utf-8

First body.

From alan@example.com Sun Mar 15 10:00:00 2026
From: Alan Turing <alan@example.com>
To: Ada Lovelace <ada@example.com>
Subject: Second mbox message
Date: Sun, 15 Mar 2026 10:00:00 -0400
Content-Type: text/plain; charset=utf-8

Second body with more text.
"""


def write_mail() -> None:
    write(ROOT / "sample.ics", ICS.replace("\n", "\r\n").encode("utf-8"))
    write(ROOT / "truncated.ics", b"BEGIN:VCALENDAR\r\nBEGIN:VEVENT\r\nSUMMARY:cut")
    write(ROOT / "corrupt.ics", b"BEGIN:VCALENDAR\r\nBEGIN:VEVENT\r\nEND:VCALENDAR\r\n")
    write(ROOT / "sample.eml", EML.replace("\n", "\r\n").encode("utf-8"))
    write(ROOT / "truncated.eml", b"From: Ada\r\nSubject: cut\r\n")
    write(ROOT / "corrupt.eml", b"\x00\x01\x02not-mail")
    write(ROOT / "sample.mbox", MBOX.encode("utf-8"))
    write(ROOT / "truncated.mbox", b"From ada@example.com Sun Mar 15 09:00:00 2026\nFrom: Ada\n")
    write(ROOT / "corrupt.mbox", b"not an mbox file\n")


def ffmpeg(args: list[str]) -> bool:
    proc = subprocess.run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", *args], stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    return proc.returncode == 0


def write_media() -> None:
    avi = ROOT / "sample.avi"
    aac = ROOT / "sample.aac"
    aac_id3 = ROOT / "sample_id3.aac"
    if not ffmpeg(
        [
            "-f",
            "lavfi",
            "-i",
            "testsrc=size=64x48:rate=10:duration=0.4",
            "-f",
            "lavfi",
            "-i",
            "sine=f=440:d=0.4",
            "-c:v",
            "mpeg4",
            "-c:a",
            "pcm_s16le",
            str(avi),
        ]
    ):
        # Fallback crafted RIFF AVI header if ffmpeg is missing.
        write(avi, crafted_avi())
    if not ffmpeg(["-f", "lavfi", "-i", "sine=f=440:d=0.3", "-c:a", "aac", "-f", "adts", str(aac)]):
        write(aac, crafted_adts())
    raw = aac.read_bytes() if aac.exists() else crafted_adts()
    id3 = b"ID3\x04\x00\x00\x00\x00\x00\x0b" + b"TIT2\x00\x00\x00\x05\x00\x00Wave"
    # fix ID3 size: payload after 10-byte header
    payload = b"TIT2" + struct.pack(">I", 4) + b"\x00\x00" + b"Wave"
    size = len(payload)
    synch = bytes([(size >> 21) & 0x7F, (size >> 14) & 0x7F, (size >> 7) & 0x7F, size & 0x7F])
    write(aac_id3, b"ID3\x04\x00\x00" + synch + payload + raw)
    data = avi.read_bytes() if avi.exists() else crafted_avi()
    write(ROOT / "truncated.avi", data[:24] if len(data) > 24 else b"RIFF\x00\x00\x00\x00AVI ")
    write(ROOT / "corrupt.avi", b"RIFF\xff\xff\xff\xffAVI ")
    adts = aac.read_bytes() if aac.exists() else crafted_adts()
    write(ROOT / "truncated.aac", adts[:3])
    write(ROOT / "corrupt.aac", b"\xff\xf0\x00\x00")


def crafted_avi() -> bytes:
    # Tiny RIFF AVI with avih + one vids stream.
    def chunk(tag: bytes, payload: bytes) -> bytes:
        pad = b"\x00" if len(payload) % 2 else b""
        return tag + struct.pack("<I", len(payload)) + payload + pad

    avih = struct.pack("<IIIIIIIIIIIIII", 100000, 0, 0, 0x10, 4, 0, 1, 0, 64, 48, 0, 0, 0, 0)
    strh = b"vids" + b"MPG4" + struct.pack("<IHHIIIIIIIIhhhh", 0, 0, 0, 0, 1, 10, 0, 4, 0, 0xFFFFFFFF, 0, 0, 0, 64, 48)
    strf = struct.pack("<IiiHHIIiiII", 40, 64, 48, 1, 24, 0x47504A4D, 0, 0, 0, 0, 0)
    strl = chunk(b"strh", strh) + chunk(b"strf", strf)
    hdrl = chunk(b"avih", avih) + b"LIST" + struct.pack("<I", 4 + len(strl)) + b"strl" + strl
    movi = b"LIST" + struct.pack("<I", 4) + b"movi"
    body = b"AVI " + b"LIST" + struct.pack("<I", 4 + len(hdrl)) + b"hdrl" + hdrl + movi
    return b"RIFF" + struct.pack("<I", len(body)) + body


def crafted_adts() -> bytes:
    # AAC LC, 44100 Hz, stereo, 7-byte header, empty-ish payload.
    # sync 0xFFF, MPEG-4, layer 0, no CRC, profile 1 (LC), freq 4, chan 2, frame length 8
    header = bytes([0xFF, 0xF1, 0x50, 0x80, 0x01, 0x1F, 0xFC])
    return header + b"\x00"


def write_arrow_zstd() -> None:
    try:
        import pyarrow as pa
        import pyarrow.ipc as ipc
    except Exception as exc:  # pragma: no cover
        print(f"arrow zstd skipped: {exc}")
        return
    table = pa.table({"id": pa.array([1, 2, 3, 4], type=pa.int32()), "name": pa.array(["Ada", "Grace", "Alan", "Edsger"])})
    sink = pa.BufferOutputStream()
    with ipc.new_file(sink, table.schema, options=ipc.IpcWriteOptions(compression="zstd")) as writer:
        writer.write_table(table)
    write(ROOT / "sample_zstd.arrow", sink.getvalue().to_pybytes())


def main() -> None:
    write_fonts()
    write_elf()
    write_mail()
    write_media()
    write_arrow_zstd()
    print("wrote wave 13 fixtures")


if __name__ == "__main__":
    main()
