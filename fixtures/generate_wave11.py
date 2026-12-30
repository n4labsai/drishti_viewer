#!/usr/bin/env python3
"""Generate small Wave 11 fixtures: 7z, RAR, xz, bzip2, and corrupt/truncated cases."""

from __future__ import annotations

import io
import os
import struct
import subprocess
import tarfile
import time
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parent
MTIME = 1_704_067_200  # 2024-01-01 00:00 UTC


def write_bytes(path: Path, data: bytes) -> None:
    path.write_bytes(data)


def run(cmd: list[str], cwd: Path | None = None) -> None:
    subprocess.run(cmd, cwd=cwd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def tar_bytes() -> bytes:
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w", format=tarfile.PAX_FORMAT) as tf:
        for name, payload, kind in [
            ("readme.txt", b"Drishti Wave 11 tar fixture\n", "file"),
            ("docs/", b"", "dir"),
            ("docs/notes.txt", b"nested notes\nsecond line\n", "file"),
        ]:
            info = tarfile.TarInfo(name=name)
            info.mtime = MTIME
            if kind == "dir":
                info.type = tarfile.DIRTYPE
                info.mode = 0o755
                tf.addfile(info)
            else:
                info.size = len(payload)
                info.mode = 0o644
                info.uname = "drishti"
                tf.addfile(info, io.BytesIO(payload))
    return buf.getvalue()


def rar4_store(name: str, payload: bytes) -> bytes:
    """Minimal RAR4 archive with one stored file (RAR 7 cannot write RAR4)."""
    sig = b"Rar!\x1a\x07\x00"
    main = bytearray()
    main += b"\x00\x00"  # crc placeholder
    main += b"\x73"  # MAIN_HEAD
    main += struct.pack("<H", 0)
    main += struct.pack("<H", 13)
    main += b"\x00" * 6
    crc = zlib.crc32(main[2:]) & 0xFFFF
    main[0:2] = struct.pack("<H", crc)

    dos = ((2024 - 1980) << 25) | (1 << 21) | (1 << 16)  # 2024-01-01 00:00:00
    name_b = name.encode("ascii")
    head_size = 32 + len(name_b)
    file_hdr = bytearray()
    file_hdr += b"\x00\x00"
    file_hdr += b"\x74"
    file_hdr += struct.pack("<H", 0)
    file_hdr += struct.pack("<H", head_size)
    file_hdr += struct.pack("<I", len(payload))
    file_hdr += struct.pack("<I", len(payload))
    file_hdr += b"\x03"  # Unix
    file_hdr += struct.pack("<I", zlib.crc32(payload) & 0xFFFFFFFF)
    file_hdr += struct.pack("<I", dos)
    file_hdr += b"\x14"  # unpack version 2.0
    file_hdr += b"\x30"  # store
    file_hdr += struct.pack("<H", len(name_b))
    file_hdr += struct.pack("<I", 0o100644)
    file_hdr += name_b
    crc = zlib.crc32(file_hdr[2:]) & 0xFFFF
    file_hdr[0:2] = struct.pack("<H", crc)

    end = bytearray()
    end += b"\x00\x00"
    end += b"\x7b"
    end += struct.pack("<H", 0x4000)
    end += struct.pack("<H", 7)
    crc = zlib.crc32(end[2:]) & 0xFFFF
    end[0:2] = struct.pack("<H", crc)
    return sig + bytes(main) + bytes(file_hdr) + payload + bytes(end)


def main() -> None:
    work = ROOT / "_wave11_src"
    if work.exists():
        for p in sorted(work.rglob("*"), reverse=True):
            if p.is_file():
                p.unlink()
            else:
                p.rmdir()
        work.rmdir()
    work.mkdir()
    (work / "docs").mkdir()
    readme = b"Drishti Wave 11 fixture\nsecond line\n"
    notes = b"nested notes\n"
    (work / "readme.txt").write_bytes(readme)
    (work / "docs" / "notes.txt").write_bytes(notes)
    text = b"Drishti gzip text fixture\nline two\nline three\n"
    (work / "notes.txt").write_bytes(text)
    for p in [work / "readme.txt", work / "docs" / "notes.txt", work / "notes.txt"]:
        os.utime(p, (MTIME, MTIME))
    os.utime(work / "docs", (MTIME, MTIME))

    tar = tar_bytes()
    write_bytes(ROOT / "sample_wave11.tar", tar)

    # 7z
    run(["7z", "a", "-t7z", "-mx=5", "-mtm=on", str(ROOT / "sample.7z"), "readme.txt", "docs"], cwd=work)
    run(["7z", "a", "-t7z", "-mx=0", str(ROOT / "sample_copy.7z"), "readme.txt", "docs"], cwd=work)
    run(["7z", "a", "-t7z", "-mhc=off", str(ROOT / "sample_plainhdr.7z"), "readme.txt"], cwd=work)
    run(["7z", "a", "-t7z", "-ms=on", str(ROOT / "sample_solid.7z"), "readme.txt", "docs/notes.txt"], cwd=work)
    run(["7z", "a", "-t7z", "-psecret", str(ROOT / "sample_enc.7z"), "readme.txt"], cwd=work)
    traversal = work / "trav"
    traversal.mkdir(exist_ok=True)
    # 7z stores the given path; add a parent-relative name via a crafted copy if needed.
    run(["7z", "a", "-t7z", "-mx=0", str(ROOT / "sample_paths.7z"), "readme.txt"], cwd=work)

    # RAR5 from rar if present; RAR4 crafted.
    rar = "rar" if subprocess.call(["bash", "-lc", "command -v rar >/dev/null"]) == 0 else None
    if rar:
        run(["rar", "a", "-idq", "-ep1", "-ol", str(ROOT / "sample.rar"), "readme.txt", "docs/notes.txt"], cwd=work)
        big = work / "big.txt"
        big.write_bytes(b"Drishti Wave 11 rar compressed payload line\n" * 400)
        os.utime(big, (MTIME, MTIME))
        run(["rar", "a", "-idq", "-m3", "-ol", str(ROOT / "sample_m3.rar"), "big.txt"], cwd=work)
        run(["rar", "a", "-idq", "-s", "-ep1", "-ol", str(ROOT / "sample_solid.rar"), "readme.txt", "docs/notes.txt"], cwd=work)
        run(["rar", "a", "-idq", "-psecret", "-ol", str(ROOT / "sample_enc.rar"), "readme.txt"], cwd=work)
        vol_src = work / "vol.bin"
        vol_src.write_bytes(os.urandom(80_000))
        for old in ROOT.glob("sample_vol*.rar"):
            old.unlink()
        run(["rar", "a", "-idq", "-v20k", "-ol", str(ROOT / "sample_vol.rar"), "vol.bin"], cwd=work)
        part = ROOT / "sample_vol.part1.rar"
        if part.exists():
            part.replace(ROOT / "sample_vol.rar")
        for extra in ROOT.glob("sample_vol.part*.rar"):
            extra.unlink()
    write_bytes(ROOT / "sample_rar4.rar", rar4_store("readme.txt", readme))

    # xz / bz2
    run(["xz", "-k", "-f", "-c", str(work / "notes.txt")], cwd=work)
    write_bytes(ROOT / "sample.txt.xz", subprocess.check_output(["xz", "-c", str(work / "notes.txt")]))
    write_bytes(ROOT / "sample.xz", subprocess.check_output(["xz", "-c", str(work / "notes.txt")]))
    write_bytes(ROOT / "sample.tar.xz", subprocess.check_output(["xz", "-c"], input=tar))
    write_bytes(ROOT / "sample.txz", subprocess.check_output(["xz", "-c"], input=tar))
    write_bytes(ROOT / "sample.txt.bz2", subprocess.check_output(["bzip2", "-c", str(work / "notes.txt")]))
    write_bytes(ROOT / "sample.bz2", subprocess.check_output(["bzip2", "-c", str(work / "notes.txt")]))
    write_bytes(ROOT / "sample.tar.bz2", subprocess.check_output(["bzip2", "-c"], input=tar))
    write_bytes(ROOT / "sample.tbz2", subprocess.check_output(["bzip2", "-c"], input=tar))
    write_bytes(ROOT / "sample.tbz", subprocess.check_output(["bzip2", "-c"], input=tar))

    # truncated / corrupt
    data7 = (ROOT / "sample.7z").read_bytes()
    write_bytes(ROOT / "truncated.7z", data7[:20])
    corrupt7 = bytearray(data7)
    if len(corrupt7) > 40:
        corrupt7[40] ^= 0xFF
    write_bytes(ROOT / "corrupt.7z", bytes(corrupt7))

    rar_path = ROOT / "sample.rar"
    if rar_path.exists():
        rd = rar_path.read_bytes()
        write_bytes(ROOT / "truncated.rar", rd[:12])
        cr = bytearray(rd)
        if len(cr) > 20:
            cr[20] ^= 0xFF
        write_bytes(ROOT / "corrupt.rar", bytes(cr))
    r4 = (ROOT / "sample_rar4.rar").read_bytes()
    write_bytes(ROOT / "truncated_rar4.rar", r4[:10])

    xz = (ROOT / "sample.txt.xz").read_bytes()
    write_bytes(ROOT / "truncated.xz", xz[:10])
    cx = bytearray(xz)
    if len(cx) > 16:
        cx[16] ^= 0xFF
    write_bytes(ROOT / "corrupt.xz", bytes(cx))
    txz = (ROOT / "sample.tar.xz").read_bytes()
    write_bytes(ROOT / "cut.tar.xz", txz[: max(24, len(txz) // 2)])

    bz = (ROOT / "sample.txt.bz2").read_bytes()
    write_bytes(ROOT / "truncated.bz2", bz[:8])
    cb = bytearray(bz)
    if len(cb) > 12:
        cb[12] ^= 0xFF
    write_bytes(ROOT / "corrupt.bz2", bytes(cb))
    tbz = (ROOT / "sample.tar.bz2").read_bytes()
    write_bytes(ROOT / "cut.tar.bz2", tbz[: max(20, len(tbz) // 2)])

    # cleanup work dir
    for p in sorted(work.rglob("*"), reverse=True):
        if p.is_file():
            p.unlink()
        else:
            p.rmdir()
    work.rmdir()
    print("wrote Wave 11 fixtures under", ROOT)


if __name__ == "__main__":
    main()
