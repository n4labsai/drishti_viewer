#!/usr/bin/env python3
"""Generate small Wave 8 fixtures: M4A, MP4, MOV, plus crafted BMFF edge cases."""

from __future__ import annotations

import math
import struct
import subprocess
import wave
from pathlib import Path

ROOT = Path(__file__).resolve().parent
WAV = ROOT / "_wave8_src.wav"
PNG = ROOT / "sample_art.png"


def write_wav(path: Path, seconds: float = 0.25, rate: int = 22050) -> None:
    n = int(seconds * rate)
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(rate)
        frames = bytearray()
        for i in range(n):
            sample = int(12000 * math.sin(2 * math.pi * 440 * i / rate))
            frames += struct.pack("<h", sample)
        wf.writeframes(bytes(frames))


def ffmpeg(args: list[str]) -> None:
    subprocess.run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", *args], check=True)


def box(typ: bytes, payload: bytes) -> bytes:
    return struct.pack(">I", 8 + len(payload)) + typ + payload


def fullbox(typ: bytes, payload: bytes, version: int = 0, flags: int = 0) -> bytes:
    return box(typ, bytes([version]) + flags.to_bytes(3, "big") + payload)


def ftyp(brand: bytes, compat: list[bytes] | None = None) -> bytes:
    body = brand + struct.pack(">I", 0)
    for c in compat or [brand, b"isom"]:
        body += c
    return box(b"ftyp", body)


def mvhd(timescale: int, duration: int, created: int = 3_100_000_000) -> bytes:
    payload = struct.pack(">II", created, created)
    payload += struct.pack(">I", timescale)
    payload += struct.pack(">I", duration)
    payload += struct.pack(">I", 0x00010000)  # rate 1.0
    payload += struct.pack(">H", 0x0100)  # volume 1.0
    payload += b"\x00" * 10
    payload += struct.pack(">9I", 0x00010000, 0, 0, 0, 0x00010000, 0, 0, 0, 0x40000000)
    payload += b"\x00" * 24
    payload += struct.pack(">I", 2)  # next track id
    return fullbox(b"mvhd", payload)


def tkhd(track_id: int, duration: int, width: int = 0, height: int = 0, volume: int = 0x0100) -> bytes:
    payload = struct.pack(">II", 3_100_000_000, 3_100_000_000)
    payload += struct.pack(">I", track_id)
    payload += b"\x00" * 4
    payload += struct.pack(">I", duration)
    payload += b"\x00" * 8
    payload += struct.pack(">HH", 0, 0)
    payload += struct.pack(">H", volume)
    payload += b"\x00" * 2
    payload += struct.pack(">9I", 0x00010000, 0, 0, 0, 0x00010000, 0, 0, 0, 0x40000000)
    payload += struct.pack(">II", width << 16, height << 16)
    return fullbox(b"tkhd", payload, flags=7)


def mdhd(timescale: int, duration: int, lang: bytes = b"und") -> bytes:
    packed = 0
    for ch in lang[:3]:
        packed = (packed << 5) | ((ch - 0x60) & 0x1F)
    payload = struct.pack(">II", 3_100_000_000, 3_100_000_000)
    payload += struct.pack(">I", timescale)
    payload += struct.pack(">I", duration)
    payload += struct.pack(">H", packed)
    payload += b"\x00\x00"
    return fullbox(b"mdhd", payload)


def hdlr(handler: bytes, name: bytes) -> bytes:
    payload = b"\x00" * 4 + handler + b"\x00" * 12 + name + b"\x00"
    return fullbox(b"hdlr", payload)


def dinf() -> bytes:
    url = fullbox(b"url ", b"", flags=1)
    dref = fullbox(b"dref", struct.pack(">I", 1) + url)
    return box(b"dinf", dref)


def stts(count: int, delta: int) -> bytes:
    return fullbox(b"stts", struct.pack(">III", 1, count, delta))


def stsc() -> bytes:
    return fullbox(b"stsc", struct.pack(">IIII", 1, 1, 1, 1))


def stsz(count: int, size: int = 4) -> bytes:
    return fullbox(b"stsz", struct.pack(">II", size, count))


def stco() -> bytes:
    return fullbox(b"stco", struct.pack(">II", 1, 0))


def mp4a_entry(rate: int = 22050, channels: int = 1) -> bytes:
    payload = b"\x00" * 6 + struct.pack(">H", 1)
    payload += b"\x00" * 8
    payload += struct.pack(">HH", channels, 16)
    payload += b"\x00" * 4
    payload += struct.pack(">I", rate << 16)
    return box(b"mp4a", payload)


def avc1_entry(width: int = 32, height: int = 24) -> bytes:
    payload = b"\x00" * 6 + struct.pack(">H", 1)
    payload += b"\x00" * 16
    payload += struct.pack(">HH", width, height)
    payload += struct.pack(">II", 0x00480000, 0x00480000)
    payload += b"\x00" * 4
    payload += struct.pack(">H", 1)
    payload += b"\x00" * 32
    payload += struct.pack(">H", 0x0018)
    payload += struct.pack(">H", 0xFFFF)
    avcc = bytes([1, 0x42, 0xC0, 0x1E, 0xFF, 0xE1, 0x00, 0x00, 0x01, 0x00, 0x00])
    payload += box(b"avcC", avcc)
    return box(b"avc1", payload)


def stsd_audio(rate: int = 22050, channels: int = 1) -> bytes:
    return fullbox(b"stsd", struct.pack(">I", 1) + mp4a_entry(rate, channels))


def stsd_video(width: int = 32, height: int = 24) -> bytes:
    return fullbox(b"stsd", struct.pack(">I", 1) + avc1_entry(width, height))


def ilst_text(tag: bytes, text: str) -> bytes:
    data = fullbox(b"data", struct.pack(">I", 0) + text.encode("utf-8"), flags=1)
    return box(tag, data)


def ilst_trkn(n: int, total: int) -> bytes:
    payload = struct.pack(">HHHH", 0, n, total, 0)
    data = fullbox(b"data", struct.pack(">I", 0) + payload, flags=0)
    return box(b"trkn", data)


def ilst_covr(png: bytes) -> bytes:
    data = fullbox(b"data", struct.pack(">I", 0) + png, flags=14)
    return box(b"covr", data)


def meta_ilst(children: bytes) -> bytes:
    hdlr_box = hdlr(b"mdir", b"appl")
    ilst = box(b"ilst", children)
    return fullbox(b"meta", hdlr_box + ilst)


def audio_trak(timescale: int = 22050, samples: int = 8, delta: int = 1024) -> bytes:
    duration = samples * delta
    stbl = box(
        b"stbl",
        stsd_audio(timescale, 1) + stts(samples, delta) + stsc() + stsz(samples) + stco(),
    )
    minf = box(b"minf", fullbox(b"smhd", b"\x00" * 4) + dinf() + stbl)
    mdia = box(b"mdia", mdhd(timescale, duration) + hdlr(b"soun", b"SoundHandler") + minf)
    return box(b"trak", tkhd(1, duration, volume=0x0100) + mdia)


def video_trak(timescale: int = 24, samples: int = 6, delta: int = 1, width: int = 32, height: int = 24) -> bytes:
    duration = samples * delta
    stbl = box(
        b"stbl",
        stsd_video(width, height) + stts(samples, delta) + stsc() + stsz(samples, 8) + stco(),
    )
    minf = box(b"minf", fullbox(b"vmhd", b"\x00" * 8, flags=1) + dinf() + stbl)
    mdia = box(b"mdia", mdhd(timescale, duration) + hdlr(b"vide", b"VideoHandler") + minf)
    return box(b"trak", tkhd(1, duration, width, height, volume=0) + mdia)


def write_crafted_m4a(path: Path, png: bytes, moov_end: bool = False) -> None:
    tags = (
        ilst_text(b"\xa9nam", "Drishti tone")
        + ilst_text(b"\xa9ART", "N4 Labs")
        + ilst_text(b"\xa9alb", "Wave 8")
        + ilst_text(b"\xa9day", "2026")
        + ilst_trkn(1, 8)
        + ilst_covr(png)
    )
    moov = box(
        b"moov",
        mvhd(22050, 8192) + audio_trak() + box(b"udta", meta_ilst(tags)),
    )
    mdat = box(b"mdat", b"\x00" * 32)
    if moov_end:
        path.write_bytes(ftyp(b"M4A ", [b"M4A ", b"mp42", b"isom"]) + mdat + moov)
    else:
        path.write_bytes(ftyp(b"M4A ", [b"M4A ", b"mp42", b"isom"]) + moov + mdat)


def write_crafted_mp4(path: Path) -> None:
    audio = audio_trak(22050, 8, 1024).replace(struct.pack(">I", 1), struct.pack(">I", 2), 1)
    moov = box(b"moov", mvhd(24, 6) + video_trak() + audio)
    mdat = box(b"mdat", b"\x00" * 64)
    path.write_bytes(ftyp(b"isom", [b"isom", b"iso2", b"mp41"]) + moov + mdat)


def write_crafted_mov(path: Path) -> None:
    # Classic QuickTime may lead with moov and use brand qt.
    udta = box(b"udta", box(b"\xa9nam", struct.pack(">H", 11) + b"\x00\x00" + b"Drishti MOV"))
    moov = box(b"moov", mvhd(24, 6) + video_trak() + udta)
    mdat = box(b"mdat", b"\x00" * 48)
    path.write_bytes(ftyp(b"qt  ", [b"qt  "]) + moov + mdat)


def write_fragmented(path: Path) -> None:
    mvex = box(b"mvex", fullbox(b"trex", struct.pack(">IIIII", 1, 1, 1024, 4, 0)))
    moov = box(b"moov", mvhd(22050, 0) + audio_trak() + mvex)
    moof = box(b"moof", fullbox(b"mfhd", struct.pack(">I", 1)))
    mdat = box(b"mdat", b"\x00" * 16)
    path.write_bytes(ftyp(b"iso5", [b"iso5", b"iso6", b"mp41"]) + moov + moof + mdat)


def frag_video_trak(timescale: int = 25) -> bytes:
    stbl = box(
        b"stbl",
        stsd_video(32, 24) + stts(0, 0) + stsc() + stsz(0, 8) + stco(),
    )
    minf = box(b"minf", fullbox(b"vmhd", b"\x00" * 8, flags=1) + dinf() + stbl)
    mdia = box(b"mdia", mdhd(timescale, 0) + hdlr(b"vide", b"VideoHandler") + minf)
    return box(b"trak", tkhd(1, 0, 32, 24, volume=0) + mdia)


def write_frag_mehd(path: Path) -> None:
    mehd = fullbox(b"mehd", struct.pack(">I", 2000))
    trex = fullbox(b"trex", struct.pack(">IIIII", 1, 1, 0, 0, 0))
    moov = box(b"moov", mvhd(1000, 0) + frag_video_trak(25) + box(b"mvex", mehd + trex))
    moof = box(b"moof", fullbox(b"mfhd", struct.pack(">I", 1)))
    path.write_bytes(ftyp(b"iso5", [b"iso5", b"mp41"]) + moov + moof + box(b"mdat", b"\x00" * 8))


def write_frag_trun(path: Path) -> None:
    trex = fullbox(b"trex", struct.pack(">IIIII", 1, 1, 0, 0, 0))
    moov = box(b"moov", mvhd(1000, 0) + frag_video_trak(25) + box(b"mvex", trex))
    tfhd = fullbox(b"tfhd", struct.pack(">II", 1, 1), flags=0x08)  # default sample duration
    tfdt = fullbox(b"tfdt", struct.pack(">I", 0))
    trun = fullbox(b"trun", struct.pack(">Ii", 50, 0), flags=0x001)  # 50 samples, use tfhd duration
    traf = box(b"traf", tfhd + tfdt + trun)
    moof = box(b"moof", fullbox(b"mfhd", struct.pack(">I", 1)) + traf)
    path.write_bytes(ftyp(b"iso5", [b"iso5", b"mp41"]) + moov + moof + box(b"mdat", b"\x00" * 8))


def write_largesize(path: Path) -> None:
    payload = b"M4A " + struct.pack(">I", 0) + b"M4A "
    ftyp_large = struct.pack(">I", 1) + b"ftyp" + struct.pack(">Q", 16 + len(payload)) + payload
    moov = box(b"moov", mvhd(22050, 8192) + audio_trak())
    mdat = box(b"mdat", b"\x00" * 8)
    path.write_bytes(ftyp_large + moov + mdat)


def write_size0(path: Path) -> None:
    moov = box(b"moov", mvhd(22050, 8192) + audio_trak())
    mdat = struct.pack(">I", 0) + b"mdat" + b"\x00" * 8
    path.write_bytes(ftyp(b"M4A ") + moov + mdat)


def write_chapters(path: Path) -> None:
    # Nero chpl: version/flags + reserved + count + entries (100ns ts + title).
    chpl_body = b"\x01\x00\x00\x00" + b"\x00" * 4 + bytes([2])
    chpl_body += struct.pack(">Q", 0) + bytes([5]) + b"Intro"
    chpl_body += struct.pack(">Q", 10_000_000) + bytes([4]) + b"Main"
    tags = ilst_text(b"\xa9nam", "Drishti chapters")
    moov = box(
        b"moov",
        mvhd(22050, 8192) + audio_trak() + box(b"udta", meta_ilst(tags) + box(b"chpl", chpl_body)),
    )
    path.write_bytes(ftyp(b"M4B ", [b"M4B ", b"M4A "]) + moov + box(b"mdat", b"\x00" * 16))


def write_qt_leading_moov(path: Path) -> None:
    moov = box(b"moov", mvhd(24, 6) + video_trak())
    mdat = box(b"mdat", b"\x00" * 24)
    path.write_bytes(moov + mdat)


def tiny_png() -> bytes:
    if PNG.exists():
        return PNG.read_bytes()
    return b"\x89PNG\r\n\x1a\n" + b"\x00" * 32


def main() -> None:
    write_wav(WAV)
    png = tiny_png()

    ffmpeg(
        [
            "-i",
            str(WAV),
            "-codec:a",
            "aac",
            "-b:a",
            "64k",
            "-metadata",
            "title=Drishti tone",
            "-metadata",
            "artist=N4 Labs",
            "-metadata",
            "album=Wave 8",
            str(ROOT / "sample.m4a"),
        ]
    )
    ffmpeg(
        [
            "-i",
            str(WAV),
            "-codec:a",
            "alac",
            "-metadata",
            "title=Drishti ALAC",
            str(ROOT / "sample_alac.m4a"),
        ]
    )
    ffmpeg(
        [
            "-f",
            "lavfi",
            "-i",
            "color=c=red:s=32x24:d=0.25:r=24",
            "-f",
            "lavfi",
            "-i",
            "sine=f=440:d=0.25",
            "-codec:v",
            "libx264",
            "-pix_fmt",
            "yuv420p",
            "-codec:a",
            "aac",
            "-shortest",
            "-metadata",
            "title=Drishti clip",
            str(ROOT / "sample.mp4"),
        ]
    )
    ffmpeg(
        [
            "-f",
            "lavfi",
            "-i",
            "color=c=blue:s=32x24:d=0.25:r=24",
            "-codec:v",
            "mpeg4",
            "-metadata",
            "title=Drishti MOV",
            str(ROOT / "sample.mov"),
        ]
    )
    ffmpeg(
        [
            "-i",
            str(ROOT / "sample.mp4"),
            "-c",
            "copy",
            "-movflags",
            "frag_keyframe+empty_moov",
            str(ROOT / "sample_frag.mp4"),
        ]
    )
    ffmpeg(
        [
            "-i",
            str(ROOT / "sample.m4a"),
            "-c",
            "copy",
            str(ROOT / "sample_moov_end.m4a"),
        ]
    )
    # Default ffmpeg often writes moov at end; also keep a crafted copy.
    write_crafted_m4a(ROOT / "sample_tags.m4a", png, moov_end=False)
    write_crafted_m4a(ROOT / "sample_moov_end_crafted.m4a", png, moov_end=True)
    write_crafted_mp4(ROOT / "sample_crafted.mp4")
    write_crafted_mov(ROOT / "sample_crafted.mov")
    write_fragmented(ROOT / "sample_frag_crafted.mp4")
    write_frag_mehd(ROOT / "sample_frag_mehd.mp4")
    write_frag_trun(ROOT / "sample_frag_trun.mp4")
    write_largesize(ROOT / "sample_largesize.m4a")
    write_size0(ROOT / "sample_size0.m4a")
    write_chapters(ROOT / "sample_chapters.m4b")
    write_qt_leading_moov(ROOT / "sample_leading.mov")

    (ROOT / "truncated.m4a").write_bytes(b"\x00\x00\x00\x18ftypM4A ")
    (ROOT / "truncated.mp4").write_bytes(b"\x00\x00\x00\x18ftypisom")
    (ROOT / "truncated.mov").write_bytes(b"\x00\x00\x00\x14ftypqt  ")
    (ROOT / "corrupt.m4a").write_bytes(b"\x00\x00\x00\x18ftypM4A \x00\x00\x00\x00M4A mp42" + struct.pack(">I", 0x7FFFFFFF) + b"moov" + b"\x00" * 8)
    (ROOT / "corrupt.mp4").write_bytes(b"\x00\x00\x00\x18ftypisom\x00\x00\x00\x00isomiso2" + struct.pack(">I", 4) + b"moov")
    (ROOT / "corrupt.mov").write_bytes(b"\x00\x00\x00\x08free" + struct.pack(">I", 2) + b"moov")
    # Deep nest: moov containing 20 nested free boxes.
    nest = b"\x00" * 8
    for _ in range(20):
        nest = box(b"free", nest)
    (ROOT / "corrupt_nest.mp4").write_bytes(ftyp(b"isom") + box(b"moov", mvhd(1000, 0) + nest))
    # Absurd stsz count.
    huge_stsz = fullbox(b"stsz", struct.pack(">II", 0, 80_000_000))
    stbl = box(b"stbl", stsd_audio() + stts(1, 1024) + stsc() + huge_stsz + stco())
    minf = box(b"minf", fullbox(b"smhd", b"\x00" * 4) + dinf() + stbl)
    mdia = box(b"mdia", mdhd(22050, 1024) + hdlr(b"soun", b"SoundHandler") + minf)
    trak = box(b"trak", tkhd(1, 1024) + mdia)
    (ROOT / "corrupt_samples.m4a").write_bytes(ftyp(b"M4A ") + box(b"moov", mvhd(22050, 1024) + trak) + box(b"mdat", b"\x00" * 8))

    WAV.unlink(missing_ok=True)
    print("wrote wave 8 fixtures")


if __name__ == "__main__":
    main()
