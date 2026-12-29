#!/usr/bin/env python3
"""Generate small Wave 7 fixtures: MP3, FLAC, OGG Vorbis, and Opus."""

from __future__ import annotations

import math
import struct
import subprocess
import wave
from pathlib import Path

ROOT = Path(__file__).resolve().parent
WAV = ROOT / "_wave7_src.wav"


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


def synchsafe(n: int) -> bytes:
    return bytes([(n >> 21) & 0x7F, (n >> 14) & 0x7F, (n >> 7) & 0x7F, n & 0x7F])


def id3v2_frame(fid: bytes, payload: bytes, version: int) -> bytes:
    if version == 2:
        return fid[:3] + len(payload).to_bytes(3, "big") + payload
    size = synchsafe(len(payload)) if version == 4 else struct.pack(">I", len(payload))
    return fid[:4] + size + b"\x00\x00" + payload


def text_frame(fid: bytes, text: str, version: int) -> bytes:
    return id3v2_frame(fid, b"\x00" + text.encode("latin-1"), version)


def apic_frame(png: bytes, version: int) -> bytes:
    payload = b"\x00image/png\x00\x03\x00" + png
    fid = b"PIC" if version == 2 else b"APIC"
    return id3v2_frame(fid, payload, version)


def wrap_id3(mp3: bytes, version: int, frames: bytes, flags: int = 0, extra: bytes = b"") -> bytes:
    body = extra + frames
    header = b"ID3" + bytes([version, 0, flags]) + synchsafe(len(body))
    return header + body + mp3


def id3v1(title: str, artist: str, album: str) -> bytes:
    def pad(s: str, n: int) -> bytes:
        raw = s.encode("latin-1")[:n]
        return raw + b"\x00" * (n - len(raw))

    return b"TAG" + pad(title, 30) + pad(artist, 30) + pad(album, 30) + pad("2026", 4) + pad("wave7", 30) + bytes([17])


def mpeg_frame(bitrate_idx: int = 9, rate_idx: int = 0, padding: int = 0) -> bytes:
    # MPEG-1 Layer III, 128 kbps, 44100 Hz, stereo. bitrate_idx 9 = 128.
    b1 = 0xFB
    b2 = ((bitrate_idx & 0xF) << 4) | ((rate_idx & 0x3) << 2) | ((padding & 1) << 1)
    header = bytes([0xFF, b1, b2, 0x00])
    bitrate = [0, 32, 40, 48, 56, 64, 80, 96, 112, 128, 160, 192, 224, 256, 320, 0][bitrate_idx] * 1000
    rate = [44100, 48000, 32000, 0][rate_idx]
    size = (144 * bitrate) // rate + padding
    return header + b"\x00" * (size - 4)


def write_cbr_mp3(path: Path, frames: int = 8) -> None:
    path.write_bytes(b"".join(mpeg_frame() for _ in range(frames)))


def write_xing_mp3(path: Path, claimed_frames: int = 40) -> None:
    frame = bytearray(mpeg_frame())
    # MPEG-1 stereo side info is 32 bytes after the 4-byte header.
    xing_at = 4 + 32
    frame[xing_at : xing_at + 4] = b"Xing"
    frame[xing_at + 4 : xing_at + 8] = struct.pack(">I", 0x1)  # frames field present
    frame[xing_at + 8 : xing_at + 12] = struct.pack(">I", claimed_frames)
    path.write_bytes(bytes(frame) + b"".join(mpeg_frame() for _ in range(3)))


def ogg_crc(data: bytes) -> int:
    crc = 0
    for byte in data:
        crc ^= byte << 24
        for _ in range(8):
            if crc & 0x80000000:
                crc = ((crc << 1) ^ 0x04C11DB7) & 0xFFFFFFFF
            else:
                crc = (crc << 1) & 0xFFFFFFFF
    return crc


def ogg_page(serial: int, seq: int, granule: int, payload: bytes, bos: bool = False, eos: bool = False) -> bytes:
    segs = []
    remaining = len(payload)
    while remaining >= 255:
        segs.append(255)
        remaining -= 255
    segs.append(remaining)
    header_type = (0x02 if bos else 0) | (0x04 if eos else 0)
    hdr = bytearray(b"OggS")
    hdr += bytes([0, header_type])
    hdr += struct.pack("<Q", granule)
    hdr += struct.pack("<I", serial)
    hdr += struct.pack("<I", seq)
    hdr += b"\x00\x00\x00\x00"
    hdr += bytes([len(segs)])
    hdr += bytes(segs)
    page = bytes(hdr) + payload
    crc = ogg_crc(page)
    return page[:22] + struct.pack("<I", crc) + page[26:]


def vorbis_ident(rate: int = 22050, channels: int = 1) -> bytes:
    body = b"\x01vorbis" + struct.pack("<I", 0) + bytes([channels]) + struct.pack("<I", rate)
    body += struct.pack("<i", 0) + struct.pack("<i", 0) + struct.pack("<i", 0)
    body += bytes([0xB8, 0x01])  # blocksizes + framing
    return body


def vorbis_comment(vendor: str, tags: list[str]) -> bytes:
    body = b"\x03vorbis" + struct.pack("<I", len(vendor)) + vendor.encode("utf-8")
    body += struct.pack("<I", len(tags))
    for tag in tags:
        raw = tag.encode("utf-8")
        body += struct.pack("<I", len(raw)) + raw
    body += b"\x01"
    return body


def opus_head(channels: int = 1, skip: int = 312, rate: int = 48000) -> bytes:
    return b"OpusHead" + bytes([1, channels]) + struct.pack("<H", skip) + struct.pack("<I", rate) + struct.pack("<h", 0) + bytes([0])


def opus_tags(vendor: str, tags: list[str]) -> bytes:
    body = b"OpusTags" + struct.pack("<I", len(vendor)) + vendor.encode("utf-8")
    body += struct.pack("<I", len(tags))
    for tag in tags:
        raw = tag.encode("utf-8")
        body += struct.pack("<I", len(raw)) + raw
    return body


def write_crafted_ogg(path: Path) -> None:
    serial = 0x44524953
    pages = [
        ogg_page(serial, 0, 0, vorbis_ident(), bos=True),
        ogg_page(serial, 1, 0, vorbis_comment("Drishti", ["TITLE=Drishti tone", "ARTIST=N4 Labs"])),
        ogg_page(serial, 2, 5512, b"\x00" * 16, eos=True),
    ]
    path.write_bytes(b"".join(pages))


def write_crafted_opus(path: Path) -> None:
    serial = 0x4F505553
    pages = [
        ogg_page(serial, 0, 0, opus_head(), bos=True),
        ogg_page(serial, 1, 0, opus_tags("Drishti", ["TITLE=Drishti opus", "ARTIST=N4 Labs"])),
        ogg_page(serial, 2, 12312, b"\x00" * 8, eos=True),
    ]
    path.write_bytes(b"".join(pages))


def write_multi_ogg(path: Path) -> None:
    a = [
        ogg_page(1, 0, 0, vorbis_ident(), bos=True),
        ogg_page(1, 1, 22050, b"\x00" * 8, eos=True),
    ]
    b = [
        ogg_page(2, 0, 0, opus_head(), bos=True),
        ogg_page(2, 1, 9600, b"\x00" * 8, eos=True),
    ]
    path.write_bytes(b"".join(a + b))


def flac_streaminfo(rate: int, channels: int, bits: int, samples: int, md5: bytes) -> bytes:
    min_block = 4096
    max_block = 4096
    packed = (rate << 44) | ((channels - 1) << 41) | ((bits - 1) << 36) | (samples & 0xFFFFFFFFF)
    body = struct.pack(">HH", min_block, max_block)
    body += b"\x00\x00\x00\x00\x00\x00"
    body += packed.to_bytes(8, "big")
    body += md5
    return body


def flac_vorbis_comment(vendor: str, tags: list[str]) -> bytes:
    body = struct.pack("<I", len(vendor)) + vendor.encode("utf-8")
    body += struct.pack("<I", len(tags))
    for tag in tags:
        raw = tag.encode("utf-8")
        body += struct.pack("<I", len(raw)) + raw
    return body


def flac_picture(png: bytes) -> bytes:
    mime = b"image/png"
    desc = b""
    body = struct.pack(">I", 3)
    body += struct.pack(">I", len(mime)) + mime
    body += struct.pack(">I", len(desc)) + desc
    body += struct.pack(">IIIII", 1, 1, 24, 0, len(png))
    body += png
    return body


def flac_seektable() -> bytes:
    # One placeholder seek point.
    return struct.pack(">Q", 0) + struct.pack(">Q", 0) + struct.pack(">H", 4096)


def flac_cuesheet() -> bytes:
    catalog = b"DRISHTIWAVE7" + b"\x00" * (128 - 12)
    body = catalog + struct.pack(">Q", 0) + bytes([0]) + b"\x00" * 258
    body += bytes([1])  # one track
    track = struct.pack(">Q", 0) + bytes([1]) + b"TRACK001" + b"\x00" * 4
    track += bytes([0]) + b"\x00" * 13 + bytes([1])  # one index
    index = struct.pack(">Q", 0) + bytes([1]) + b"\x00" * 3
    return body + track + index


def write_crafted_flac(path: Path, png: bytes | None) -> None:
    blocks = [
        (0, flac_streaminfo(22050, 1, 16, 5512, bytes(range(16)))),
        (4, flac_vorbis_comment("Drishti", ["TITLE=Drishti tone", "ARTIST=N4 Labs"])),
        (3, flac_seektable()),
        (5, flac_cuesheet()),
    ]
    if png:
        blocks.append((6, flac_picture(png)))
    out = bytearray(b"fLaC")
    for i, (btype, payload) in enumerate(blocks):
        last = 1 if i == len(blocks) - 1 else 0
        out.append((last << 7) | btype)
        out += len(payload).to_bytes(3, "big")
        out += payload
    path.write_bytes(bytes(out))


def tiny_png() -> bytes:
    return (ROOT / "sample_art.png").read_bytes() if (ROOT / "sample_art.png").exists() else (
        b"\x89PNG\r\n\x1a\n" + b"\x00" * 32
    )


def main() -> None:
    write_wav(WAV)
    png = tiny_png()

    ffmpeg(["-i", str(WAV), "-codec:a", "libmp3lame", "-b:a", "64k", str(ROOT / "sample_plain.mp3")])
    plain = (ROOT / "sample_plain.mp3").read_bytes()
    frames_v23 = b"".join(
        [
            text_frame(b"TIT2", "Drishti tone", 3),
            text_frame(b"TPE1", "N4 Labs", 3),
            text_frame(b"TALB", "Wave 7", 3),
            apic_frame(png, 3),
        ]
    )
    (ROOT / "sample.mp3").write_bytes(wrap_id3(plain, 3, frames_v23) + id3v1("Drishti tone", "N4 Labs", "Wave 7"))

    frames_v24 = b"".join(
        [
            text_frame(b"TIT2", "Drishti v24", 4),
            text_frame(b"TPE1", "N4 Labs", 4),
        ]
    )
    ext = synchsafe(6) + b"\x01\x00" + b"\x00\x00\x00\x00"  # v2.4 extended header, 10 bytes total claimed via synchsafe size 6? 
    # ID3v2.4 extended header size is synchsafe and includes the size field. Use 6: size(4)+flag(1)+pad(1) — actually minimum is 6.
    ext = synchsafe(6) + bytes([1, 0])
    (ROOT / "sample_id3v24.mp3").write_bytes(wrap_id3(plain, 4, frames_v24, flags=0x40, extra=ext))

    frames_v22 = text_frame(b"TT2", "Drishti v22", 2) + text_frame(b"TP1", "N4 Labs", 2)
    (ROOT / "sample_id3v22.mp3").write_bytes(wrap_id3(plain, 2, frames_v22))

    # Unsynchronised ID3v2.3 tag with a 0xFF byte in the title payload.
    unsync_title = text_frame(b"TIT2", "A\xffB", 3)
    raw_body = unsync_title
    unsync_body = raw_body.replace(b"\xff", b"\xff\x00")
    (ROOT / "sample_unsync.mp3").write_bytes(b"ID3" + bytes([3, 0, 0x80]) + synchsafe(len(unsync_body)) + unsync_body + plain)

    write_cbr_mp3(ROOT / "sample_cbr.mp3")
    write_xing_mp3(ROOT / "sample_vbr.mp3")
    (ROOT / "sample_id3v1.mp3").write_bytes(plain + id3v1("ID3v1 title", "ID3v1 artist", "ID3v1 album"))

    ffmpeg(["-i", str(WAV), "-codec:a", "flac", str(ROOT / "sample.flac")])
    # Keep a crafted metadata-only FLAC for tags/cuesheet/picture even if ffmpeg tags differ.
    write_crafted_flac(ROOT / "sample_meta.flac", png)

    ffmpeg(["-i", str(WAV), "-codec:a", "libvorbis", "-q:a", "3", str(ROOT / "sample.ogg")])
    ffmpeg(["-i", str(WAV), "-codec:a", "libopus", "-b:a", "48k", str(ROOT / "sample.opus")])
    write_crafted_ogg(ROOT / "sample_tags.ogg")
    write_crafted_opus(ROOT / "sample_tags.opus")
    write_multi_ogg(ROOT / "sample_multi.ogg")

    (ROOT / "truncated.mp3").write_bytes(b"ID3\x03\x00\x00\x00\x00\x00\x20")
    (ROOT / "corrupt.mp3").write_bytes(b"ID3\x03\x00\x00\x7f\x7f\x7f\x7f" + b"\x00" * 8)
    (ROOT / "truncated.flac").write_bytes(b"fLaC\x00\x00")
    (ROOT / "corrupt.flac").write_bytes(b"fLaC" + bytes([0x80, 0x00, 0x00, 0x22]) + b"\x00" * 8)
    (ROOT / "truncated.ogg").write_bytes(b"OggS\x00")
    (ROOT / "corrupt.ogg").write_bytes(b"OggS" + b"\x00" * 23 + b"\x00")  # nsegs=0 page
    huge = ogg_page(1, 0, 0, b"\x01vorbis" + b"\x00" * 8, bos=True)
    bad = bytearray(huge)
    bad[22] ^= 0xFF
    (ROOT / "corrupt_crc.ogg").write_bytes(bytes(bad))

    WAV.unlink(missing_ok=True)
    (ROOT / "sample_plain.mp3").unlink(missing_ok=True)
    print("wrote wave 7 fixtures")


if __name__ == "__main__":
    main()
