#!/usr/bin/env python3
"""Generate small Wave 9 fixtures: MKV, WebM, plus crafted EBML edge cases."""

from __future__ import annotations

import struct
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def ffmpeg(args: list[str]) -> None:
    subprocess.run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", *args], check=True)


def vint_size(n: int) -> bytes:
    if n < 0x7F:
        return bytes([0x80 | n])
    if n < 0x3FFF:
        return bytes([0x40 | (n >> 8), n & 0xFF])
    if n < 0x1FFFFF:
        return bytes([0x20 | (n >> 16), (n >> 8) & 0xFF, n & 0xFF])
    if n < 0x0FFFFFFF:
        return bytes([0x10 | (n >> 24), (n >> 16) & 0xFF, (n >> 8) & 0xFF, n & 0xFF])
    raise ValueError(f"size too large: {n}")


def el_id(i: int) -> bytes:
    if i <= 0xFF:
        return bytes([i])
    if i <= 0xFFFF:
        return struct.pack(">H", i)
    if i <= 0xFFFFFF:
        return struct.pack(">I", i)[1:]
    return struct.pack(">I", i)


def elem(i: int, payload: bytes) -> bytes:
    return el_id(i) + vint_size(len(payload)) + payload


def uint_elem(i: int, value: int, width: int | None = None) -> bytes:
    if width is None:
        width = 1
        v = value
        while v > 0xFF:
            width += 1
            v >>= 8
    return elem(i, value.to_bytes(width, "big"))


def str_elem(i: int, text: str) -> bytes:
    return elem(i, text.encode("utf-8"))


def float_elem(i: int, value: float) -> bytes:
    return elem(i, struct.pack(">d", value))


def ebml_header(doctype: str, version: int = 4) -> bytes:
    body = (
        uint_elem(0x4286, 1)
        + uint_elem(0x42F7, 1)
        + uint_elem(0x42F2, 4)
        + uint_elem(0x42F3, 8)
        + str_elem(0x4282, doctype)
        + uint_elem(0x4287, version)
        + uint_elem(0x4285, 2)
    )
    return elem(0x1A45DFA3, body)


def info_block(duration: float | None, title: str, muxing: str = "drishti-wave9", writing: str = "generate_wave9") -> bytes:
    body = uint_elem(0x2AD7B1, 1_000_000, 3)
    if duration is not None:
        body += float_elem(0x4489, duration)
    body += str_elem(0x4D80, muxing)
    body += str_elem(0x5741, writing)
    if title:
        body += str_elem(0x7BA9, title)
    return elem(0x1549A966, body)


def video_track(number: int, codec: str, w: int, h: int, fps: float = 24.0) -> bytes:
    video = uint_elem(0xB0, w) + uint_elem(0xBA, h) + float_elem(0x2383E3, fps)
    body = (
        uint_elem(0xD7, number)
        + uint_elem(0x73C5, number)
        + uint_elem(0x83, 1)
        + str_elem(0x86, codec)
        + str_elem(0x22B59C, "und")
        + elem(0xE0, video)
    )
    return elem(0xAE, body)


def audio_track(number: int, codec: str, rate: float = 48000.0, channels: int = 2) -> bytes:
    audio = float_elem(0xB5, rate) + uint_elem(0x9F, channels)
    body = (
        uint_elem(0xD7, number)
        + uint_elem(0x73C5, number)
        + uint_elem(0x83, 2)
        + str_elem(0x86, codec)
        + str_elem(0x22B59C, "eng")
        + elem(0xE1, audio)
    )
    return elem(0xAE, body)


def subtitle_track(number: int, codec: str = "S_TEXT/UTF8") -> bytes:
    body = (
        uint_elem(0xD7, number)
        + uint_elem(0x73C5, number)
        + uint_elem(0x83, 17)
        + str_elem(0x86, codec)
        + str_elem(0x22B59C, "eng")
        + str_elem(0x536E, "English")
        + uint_elem(0x55AA, 1)
    )
    return elem(0xAE, body)


def tracks_block(*entries: bytes) -> bytes:
    return elem(0x1654AE6B, b"".join(entries))


def tags_block(*pairs: tuple[str, str]) -> bytes:
    simples = b""
    for name, value in pairs:
        simples += elem(0x67C8, str_elem(0x45A3, name) + str_elem(0x4487, value))
    return elem(0x1254C367, elem(0x7373, elem(0x63C0, b"") + simples))


def chapters_block(*chapters: tuple[int, str]) -> bytes:
    atoms = b""
    for start_ns, title in chapters:
        display = elem(0x80, str_elem(0x85, title) + str_elem(0x437C, "eng"))
        atoms += elem(0xB6, uint_elem(0x91, start_ns, 8) + display)
    return elem(0x1043A770, elem(0x45B9, atoms))


def attachments_block(name: str, mime: str, data: bytes) -> bytes:
    attached = str_elem(0x466E, name) + str_elem(0x4660, mime) + elem(0x465C, data)
    return elem(0x1941A469, elem(0x61A7, attached))


def cues_block(n: int = 2) -> bytes:
    points = b""
    for i in range(n):
        points += elem(0xBB, uint_elem(0xB3, i * 100) + elem(0xB7, uint_elem(0xF7, 1) + uint_elem(0xF1, 0)))
    return elem(0x1C53BB6B, points)


def cluster_block(timestamp: int, payload: bytes = b"\x00" * 8) -> bytes:
    return elem(0x1F43B675, uint_elem(0xE7, timestamp) + payload)


def seek_entry(seek_id: int, pos: int) -> bytes:
    id_bytes = el_id(seek_id)
    return elem(0x4DBB, elem(0x53AB, id_bytes) + uint_elem(0x53AC, pos, 2 if pos < 0x3FFF else 4))


def write_crafted_webm(path: Path) -> None:
    tracks = tracks_block(video_track(1, "V_VP9", 32, 24, 12.0), audio_track(2, "A_OPUS", 48000.0, 1))
    info = info_block(250.0, "Drishti WebM")
    tags = tags_block(("TITLE", "Drishti WebM"), ("ARTIST", "N4 Labs"))
    cluster = cluster_block(0)
    # SeekHead is filled after we know offsets relative to Segment data.
    dummy_seek = elem(0x114D9B74, seek_entry(0x1549A966, 0) + seek_entry(0x1654AE6B, 0) + seek_entry(0x1254C367, 0))
    body_wo = dummy_seek + cluster + info + tracks + tags
    # recompute
    seek_len = len(dummy_seek)
    cluster_off = seek_len
    info_off = cluster_off + len(cluster)
    tracks_off = info_off + len(info)
    tags_off = tracks_off + len(tracks)
    seek = elem(
        0x114D9B74,
        seek_entry(0x1549A966, info_off) + seek_entry(0x1654AE6B, tracks_off) + seek_entry(0x1254C367, tags_off),
    )
    if len(seek) != seek_len:
        # sizes changed; rebuild with actual seek length
        seek_len = len(seek)
        cluster_off = seek_len
        info_off = cluster_off + len(cluster)
        tracks_off = info_off + len(info)
        tags_off = tracks_off + len(tracks)
        seek = elem(
            0x114D9B74,
            seek_entry(0x1549A966, info_off) + seek_entry(0x1654AE6B, tracks_off) + seek_entry(0x1254C367, tags_off),
        )
    segment = elem(0x18538067, seek + cluster + info + tracks + tags)
    path.write_bytes(ebml_header("webm") + segment)


def write_crafted_mkv(path: Path) -> None:
    tracks = tracks_block(
        video_track(1, "V_MPEG4/ISO/AVC", 32, 24, 24.0),
        audio_track(2, "A_AAC", 22050.0, 1),
        subtitle_track(3),
    )
    info = info_block(250.0, "Drishti MKV")
    tags = tags_block(("TITLE", "Drishti clip"), ("ARTIST", "N4 Labs"), ("ALBUM", "Wave 9"))
    chapters = chapters_block((0, "Intro"), (100_000_000, "Main"))
    attach = attachments_block("cover.png", "image/png", b"\x89PNG\r\n\x1a\n" + b"\x00" * 16)
    cues = cues_block(3)
    cluster = cluster_block(0)
    parts_meta = [info, tracks, tags, chapters, attach, cues]
    dummy = elem(0x114D9B74, b"".join(seek_entry(i, 0) for i in (0x1549A966, 0x1654AE6B, 0x1254C367, 0x1043A770, 0x1941A469, 0x1C53BB6B)))
    seek_len = len(dummy)
    off = seek_len + len(cluster)
    offsets = []
    for part in parts_meta:
        offsets.append(off)
        off += len(part)
    ids = [0x1549A966, 0x1654AE6B, 0x1254C367, 0x1043A770, 0x1941A469, 0x1C53BB6B]
    seek = elem(0x114D9B74, b"".join(seek_entry(i, p) for i, p in zip(ids, offsets)))
    if len(seek) != seek_len:
        seek_len = len(seek)
        off = seek_len + len(cluster)
        offsets = []
        for part in parts_meta:
            offsets.append(off)
            off += len(part)
        seek = elem(0x114D9B74, b"".join(seek_entry(i, p) for i, p in zip(ids, offsets)))
    segment = elem(0x18538067, seek + cluster + b"".join(parts_meta))
    path.write_bytes(ebml_header("matroska") + segment)


def write_crafted_audio(path: Path, doctype: str, codec: str) -> None:
    tracks = tracks_block(audio_track(1, codec, 22050.0, 1))
    info = info_block(250.0, "Drishti audio")
    tags = tags_block(("TITLE", "Drishti tone"))
    cluster = cluster_block(0)
    segment = elem(0x18538067, info + tracks + tags + cluster)
    path.write_bytes(ebml_header(doctype) + segment)


def write_live_webm(path: Path) -> None:
    tracks = tracks_block(video_track(1, "V_VP8", 32, 24, 8.0), audio_track(2, "A_OPUS", 48000.0, 1))
    info = info_block(None, "Live WebM")
    clusters = cluster_block(0) + cluster_block(200)
    # unknown-size Segment
    payload = info + tracks + clusters
    segment = el_id(0x18538067) + b"\xff" + payload
    path.write_bytes(ebml_header("webm", 4) + segment)


def write_seek_late_meta(path: Path) -> None:
    """Info/Tracks sit after a Cluster; SeekHead jumps to them."""
    write_crafted_webm(path)


def write_malformed() -> None:
    (ROOT / "truncated.webm").write_bytes(b"\x1a\x45\xdf\xa3")
    (ROOT / "truncated.mkv").write_bytes(b"\x1a\x45\xdf\xa3\x01\x00")
    # size past EOF
    (ROOT / "corrupt.webm").write_bytes(ebml_header("webm") + el_id(0x18538067) + vint_size(0x3FFE) + b"\x00" * 8)
    (ROOT / "corrupt.mkv").write_bytes(b"\x1a\x45\xdf\xa3" + b"\x00" + b"\x00" * 8)
    # invalid VINT (leading zero)
    (ROOT / "corrupt_vint.mkv").write_bytes(ebml_header("matroska") + b"\x00\x81\x00")
    # deep nest of master Tracks
    nest = tracks_block(video_track(1, "V_VP9", 16, 16))
    for _ in range(16):
        nest = elem(0x1654AE6B, nest)
    (ROOT / "corrupt_nest.mkv").write_bytes(ebml_header("matroska") + elem(0x18538067, info_block(100.0, "nest") + nest))
    # huge string
    huge = elem(0x7BA9, b"A" * 5000)
    info = elem(0x1549A966, uint_elem(0x2AD7B1, 1_000_000, 3) + huge)
    (ROOT / "corrupt_string.webm").write_bytes(ebml_header("webm") + elem(0x18538067, info + tracks_block(video_track(1, "V_VP8", 16, 16))))
    # unknown-size Info
    bad_info = el_id(0x1549A966) + b"\xff" + uint_elem(0x2AD7B1, 1_000_000, 3)
    (ROOT / "corrupt_unknown.webm").write_bytes(ebml_header("webm") + elem(0x18538067, bad_info))
    # absurd MaxIDLength
    body = uint_elem(0x42F2, 8) + str_elem(0x4282, "webm")
    (ROOT / "corrupt_maxlen.webm").write_bytes(elem(0x1A45DFA3, body) + elem(0x18538067, info_block(10.0, "x")))


def write_ffmpeg_fixtures() -> None:
    ffmpeg(
        [
            "-f",
            "lavfi",
            "-i",
            "testsrc=size=32x24:rate=12:duration=0.25",
            "-f",
            "lavfi",
            "-i",
            "sine=f=440:d=0.25",
            "-c:v",
            "libvpx-vp9",
            "-b:v",
            "80k",
            "-c:a",
            "libopus",
            "-metadata",
            "title=Drishti WebM",
            "-shortest",
            str(ROOT / "sample.webm"),
        ]
    )
    srt = ROOT / "_wave9.srt"
    srt.write_text("1\n00:00:00,000 --> 00:00:00,200\nHello Drishti\n", encoding="utf-8")
    meta = ROOT / "_wave9.ffmeta"
    meta.write_text(
        ";FFMETADATA1\n"
        "title=Drishti clip\n"
        "artist=N4 Labs\n"
        "album=Wave 9\n"
        "\n"
        "[CHAPTER]\nTIMEBASE=1/1000\nSTART=0\nEND=100\ntitle=Intro\n"
        "\n"
        "[CHAPTER]\nTIMEBASE=1/1000\nSTART=100\nEND=250\ntitle=Main\n",
        encoding="utf-8",
    )
    attach = ROOT / "sample_art.png"
    ffmpeg(
        [
            "-f",
            "lavfi",
            "-i",
            "testsrc=size=32x24:rate=24:duration=0.25",
            "-f",
            "lavfi",
            "-i",
            "sine=f=440:d=0.25",
            "-i",
            str(srt),
            "-i",
            str(meta),
            "-attach",
            str(attach),
            "-metadata:s:t",
            "mimetype=image/png",
            "-map",
            "0:v",
            "-map",
            "1:a",
            "-map",
            "2:s",
            "-map_metadata",
            "3",
            "-map_chapters",
            "3",
            "-c:v",
            "libx264",
            "-pix_fmt",
            "yuv420p",
            "-c:a",
            "aac",
            "-c:s",
            "srt",
            "-metadata",
            "title=Drishti clip",
            "-shortest",
            str(ROOT / "sample.mkv"),
        ]
    )
    ffmpeg(
        [
            "-f",
            "lavfi",
            "-i",
            "sine=f=440:d=0.25",
            "-c:a",
            "libopus",
            "-f",
            "webm",
            "-metadata",
            "title=Drishti tone",
            str(ROOT / "sample.weba"),
        ]
    )
    ffmpeg(
        [
            "-f",
            "lavfi",
            "-i",
            "sine=f=440:d=0.25",
            "-c:a",
            "aac",
            "-f",
            "matroska",
            "-metadata",
            "title=Drishti tone",
            str(ROOT / "sample.mka"),
        ]
    )
    ffmpeg(
        [
            "-f",
            "lavfi",
            "-i",
            "testsrc=size=32x24:rate=8:duration=0.4",
            "-c:v",
            "libvpx",
            "-f",
            "webm",
            "-live",
            "1",
            str(ROOT / "sample_live.webm"),
        ]
    )
    srt.unlink(missing_ok=True)
    meta.unlink(missing_ok=True)


def main() -> None:
    write_crafted_webm(ROOT / "sample_crafted.webm")
    write_crafted_mkv(ROOT / "sample_crafted.mkv")
    write_crafted_audio(ROOT / "sample_crafted.weba", "webm", "A_OPUS")
    write_crafted_audio(ROOT / "sample_crafted.mka", "matroska", "A_AAC")
    write_live_webm(ROOT / "sample_live_crafted.webm")
    write_seek_late_meta(ROOT / "sample_seek.webm")
    write_malformed()
    try:
        write_ffmpeg_fixtures()
    except (subprocess.CalledProcessError, FileNotFoundError) as exc:
        print(f"ffmpeg fixtures skipped: {exc}")
    print("wrote wave 9 fixtures")


if __name__ == "__main__":
    main()
