#!/usr/bin/env python3
"""Generate small Wave 10 fixtures: tar, gzip, zstd, and corrupt/truncated cases."""

from __future__ import annotations

import gzip
import io
import os
import random
import tarfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def write_bytes(path: Path, data: bytes) -> None:
    path.write_bytes(data)


def tar_bytes(entries: list[tuple[str, bytes, str]], fmt: int = tarfile.PAX_FORMAT) -> bytes:
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w", format=fmt) as tf:
        for name, payload, kind in entries:
            info = tarfile.TarInfo(name=name)
            info.mtime = 1_704_067_200
            if kind == "dir":
                info.type = tarfile.DIRTYPE
                info.mode = 0o755
                tf.addfile(info)
            elif kind == "sym":
                info.type = tarfile.SYMTYPE
                info.linkname = payload.decode("utf-8")
                info.mode = 0o777
                tf.addfile(info)
            else:
                info.size = len(payload)
                info.mode = 0o644
                info.uname = "drishti"
                info.gname = "n4labs"
                tf.addfile(info, io.BytesIO(payload))
    return buf.getvalue()


def main() -> None:
    sample = tar_bytes(
        [
            ("readme.txt", b"Drishti Wave 10 tar fixture\n", "file"),
            ("docs/", b"", "dir"),
            ("docs/notes.txt", b"nested notes\nsecond line\n", "file"),
            ("link-readme", b"readme.txt", "sym"),
        ]
    )
    write_bytes(ROOT / "sample.tar", sample)

    long_name = "very-long-directory-name/" + ("n" * 120) + ".txt"
    long_tar = tar_bytes(
        [("short.txt", b"short\n", "file"), (long_name, b"gnu long name payload\n", "file")],
        fmt=tarfile.GNU_FORMAT,
    )
    write_bytes(ROOT / "sample_long.tar", long_tar)

    pax_name = "pax/" + ("p" * 180) + ".txt"
    pax_tar = tar_bytes(
        [(pax_name, b"pax path override\n", "file"), ("pax/plain.txt", b"plain pax member\n", "file")],
        fmt=tarfile.PAX_FORMAT,
    )
    write_bytes(ROOT / "sample_pax.tar", pax_tar)

    traversal = tar_bytes(
        [
            ("../escape.txt", b"should display only\n", "file"),
            ("/abs/path.txt", b"absolute name\n", "file"),
            ("ok.txt", b"safe\n", "file"),
        ]
    )
    write_bytes(ROOT / "sample_paths.tar", traversal)

    gz_tar = gzip.compress(sample, mtime=1_704_067_200)
    # gzip.compress does not set FNAME; rewrite with a header name.
    named = io.BytesIO()
    with gzip.GzipFile(filename="sample.tar", mode="wb", fileobj=named, mtime=1_704_067_200) as gz:
        gz.write(sample)
    write_bytes(ROOT / "sample.tar.gz", named.getvalue())
    write_bytes(ROOT / "sample.tgz", named.getvalue())

    text = b"Drishti gzip text fixture\nline two\nline three\n"
    text_gz = io.BytesIO()
    with gzip.GzipFile(filename="notes.txt", mode="wb", fileobj=text_gz, mtime=1_704_067_200) as gz:
        gz.write(text)
    write_bytes(ROOT / "sample.txt.gz", text_gz.getvalue())

    member_a = gzip.compress(b"member-one\n", mtime=1)
    member_b = gzip.compress(b"member-two\n", mtime=2)
    write_bytes(ROOT / "sample_multi.gz", member_a + member_b)

    try:
        import zstandard
    except ImportError:
        zstandard = None

    def zstd_bytes(payload: bytes) -> bytes:
        if zstandard is not None:
            return zstandard.ZstdCompressor(level=3).compress(payload)
        import subprocess

        proc = subprocess.run(["zstd", "-q", "-c"], input=payload, stdout=subprocess.PIPE, check=True)
        return proc.stdout

    write_bytes(ROOT / "sample.tar.zst", zstd_bytes(sample))
    write_bytes(ROOT / "sample.tzst", zstd_bytes(sample))
    write_bytes(ROOT / "sample.txt.zst", zstd_bytes(text))
    write_bytes(ROOT / "sample.zst", zstd_bytes(text))

    write_bytes(ROOT / "truncated.tar", sample[:600])
    write_bytes(ROOT / "truncated.tar.gz", named.getvalue()[:20])
    cut_src = io.BytesIO()
    with tarfile.open(fileobj=cut_src, mode="w") as tf:
        for i in range(80):
            rng = random.Random(1000 + i)
            payload = bytes(rng.randrange(256) for _ in range(1200))
            info = tarfile.TarInfo(name=f"cut{i:03d}.txt")
            info.size = len(payload)
            info.mtime = 1_704_067_200
            info.mode = 0o644
            tf.addfile(info, io.BytesIO(payload))
    cut_gz = gzip.compress(cut_src.getvalue(), mtime=1_704_067_200)
    write_bytes(ROOT / "cut.tar.gz", cut_gz[:4000] if len(cut_gz) > 4000 else cut_gz[: max(64, len(cut_gz) // 2)])
    zero_gz = io.BytesIO()
    with gzip.GzipFile(filename="zero.txt", mode="wb", fileobj=zero_gz, mtime=0) as gz:
        gz.write(b"mtime zero\n")
    write_bytes(ROOT / "sample_mtime0.gz", zero_gz.getvalue())
    write_bytes(ROOT / "truncated.zst", zstd_bytes(sample)[:8])
    write_bytes(ROOT / "corrupt.tar", b"not a tar header" + b"\x00" * 600)
    write_bytes(ROOT / "corrupt.gz", b"\x1f\x8b\x08\x00" + b"\xff" * 24)
    write_bytes(ROOT / "corrupt.zst", b"\x28\xb5\x2f\xfd" + b"\x00" * 12)

    print("wrote Wave 10 fixtures under", ROOT)


if __name__ == "__main__":
    main()
