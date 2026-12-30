#!/usr/bin/env python3
"""Generate large inputs and compare Drishti with common CLI tools."""

from __future__ import annotations

import argparse
import shutil
import sqlite3
import statistics
import subprocess
import sys
import time
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
DRISHTI = ROOT / "drishti"
TIME_BIN = "/usr/bin/time"


def write_large_yaml(path: Path, n: int = 8000) -> None:
    lines = ["name: Drishti", "items:"]
    for i in range(n):
        lines.append(f"  - id: {i}")
        lines.append(f"    label: item-{i}")
        lines.append("    ok: true")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def write_large_toml(path: Path, n: int = 4000) -> None:
    lines = ['title = "Drishti"', ""]
    for i in range(n):
        lines.append("[[item]]")
        lines.append(f"id = {i}")
        lines.append(f'label = "item-{i}"')
        lines.append("ok = true")
        lines.append("")
    path.write_text("\n".join(lines), encoding="utf-8")


def write_large_xml(path: Path, n: int = 8000) -> None:
    parts = ['<?xml version="1.0"?>', "<catalog>"]
    for i in range(n):
        parts.append(f'  <item id="{i}"><label>item-{i}</label></item>')
    parts.append("</catalog>")
    path.write_text("\n".join(parts) + "\n", encoding="utf-8")


def write_large_ini(path: Path, n: int = 100_000) -> None:
    with path.open("w", encoding="utf-8") as fh:
        fh.write("[root]\nname = Drishti\n")
        for i in range(n):
            fh.write(f"key{i} = value-{i}\n")


def write_large_sqlite(path: Path, n: int = 1_000_000) -> None:
    if path.exists():
        path.unlink()
    con = sqlite3.connect(path)
    con.execute("PRAGMA journal_mode=OFF")
    con.execute("PRAGMA synchronous=OFF")
    con.execute("CREATE TABLE events (id INTEGER PRIMARY KEY, name TEXT, n INTEGER)")
    con.executemany(
        "INSERT INTO events(name, n) VALUES (?, ?)",
        ((f"row-{i}", i) for i in range(n)),
    )
    con.commit()
    con.close()


def write_large_parquet(path: Path, n: int = 1_000_000) -> None:
    import pyarrow as pa
    import pyarrow.parquet as pq

    schema = pa.schema([("id", pa.int32()), ("name", pa.string()), ("ok", pa.bool_())])
    writer = pq.ParquetWriter(path, schema, compression="snappy", use_dictionary=True)
    step = 100_000
    for start in range(0, n, step):
        count = min(step, n - start)
        table = pa.table(
            {
                "id": pa.array(range(start, start + count), type=pa.int32()),
                "name": pa.array([f"row-{i}" for i in range(start, start + count)]),
                "ok": pa.array([i % 2 == 0 for i in range(start, start + count)]),
            }
        )
        writer.write_table(table)
    writer.close()


def write_large_arrow(path: Path, n: int = 200_000) -> None:
    import pyarrow as pa
    import pyarrow.ipc as ipc

    schema = pa.schema([("id", pa.int32()), ("name", pa.string()), ("ok", pa.bool_())])
    with ipc.new_file(path, schema) as writer:
        step = 50_000
        for start in range(0, n, step):
            count = min(step, n - start)
            table = pa.table(
                {
                    "id": pa.array(range(start, start + count), type=pa.int32()),
                    "name": pa.array([f"row-{i}" for i in range(start, start + count)]),
                    "ok": pa.array([i % 2 == 0 for i in range(start, start + count)]),
                }
            )
            writer.write_table(table)


def write_large_avro(path: Path, n: int = 200_000) -> None:
    import fastavro

    schema = fastavro.parse_schema(
        {
            "type": "record",
            "name": "Row",
            "fields": [
                {"name": "id", "type": "int"},
                {"name": "name", "type": "string"},
                {"name": "ok", "type": "boolean"},
            ],
        }
    )
    records = ({"id": i, "name": f"row-{i}", "ok": i % 2 == 0} for i in range(n))
    with path.open("wb") as fh:
        fastavro.writer(fh, schema, records, codec="null")


def write_large_wav(path: Path, seconds: int = 30, rate: int = 44100) -> None:
    import math
    import struct
    import wave

    n = seconds * rate
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(rate)
        frames = bytearray()
        for i in range(n):
            left = int(12000 * math.sin(2 * math.pi * 440 * i / rate))
            right = int(8000 * math.sin(2 * math.pi * 660 * i / rate))
            frames += struct.pack("<hh", left, right)
        wf.writeframes(bytes(frames))


def median_ms(cmd: list[str], runs: int) -> float | None:
    times: list[float] = []
    for _ in range(runs):
        start = time.perf_counter()
        proc = subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        elapsed = (time.perf_counter() - start) * 1000.0
        if proc.returncode != 0:
            return None
        times.append(elapsed)
    return statistics.median(times)


def measure(cmd: list[str], runs: int) -> dict[str, float] | None:
    walls: list[float] = []
    cpus: list[float] = []
    rss: list[float] = []
    time_bin = TIME_BIN if Path(TIME_BIN).exists() else None
    for _ in range(runs):
        start = time.perf_counter()
        if time_bin:
            proc = subprocess.run(
                [time_bin, "-f", "%U %S %M", *cmd],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.PIPE,
                text=True,
            )
            elapsed = (time.perf_counter() - start) * 1000.0
            if proc.returncode != 0:
                return None
            lines = [ln for ln in proc.stderr.strip().splitlines() if ln.strip()]
            if not lines:
                return None
            parts = lines[-1].split()
            if len(parts) < 3:
                return None
            walls.append(elapsed)
            cpus.append((float(parts[0]) + float(parts[1])) * 1000.0)
            rss.append(float(parts[2]) / 1024.0)
        else:
            proc = subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            if proc.returncode != 0:
                return None
            walls.append((time.perf_counter() - start) * 1000.0)
            cpus.append(0.0)
            rss.append(0.0)
    return {
        "wall_ms": statistics.median(walls),
        "cpu_ms": statistics.median(cpus),
        "rss_mib": statistics.median(rss),
    }


def tool_exists(name: str) -> bool:
    return shutil.which(name) is not None


def print_wave4(args: argparse.Namespace) -> None:
    yaml_path = args.out / "large.yaml"
    toml_path = args.out / "large.toml"
    xml_path = args.out / "large.xml"
    write_large_yaml(yaml_path)
    write_large_toml(toml_path)
    write_large_xml(xml_path)

    jobs: list[tuple[str, list[str]]] = [
        ("drishti large.yaml --all", [str(DRISHTI), "--all", "--plain", str(yaml_path)]),
        ("drishti large.toml --all", [str(DRISHTI), "--all", "--plain", str(toml_path)]),
        ("drishti large.xml --all", [str(DRISHTI), "--all", "--plain", str(xml_path)]),
        ("cat large.yaml", ["cat", str(yaml_path)]),
        ("cat large.toml", ["cat", str(toml_path)]),
        ("cat large.xml", ["cat", str(xml_path)]),
    ]
    if tool_exists("yq"):
        jobs.append(("yq . large.yaml", ["yq", ".", str(yaml_path)]))
    if tool_exists("xmllint"):
        jobs.append(("xmllint --format large.xml", ["xmllint", "--format", str(xml_path)]))
    jobs.append(
        (
            "python3 yaml.safe_load large.yaml",
            [sys.executable, "-c", "import sys,yaml; yaml.safe_load(open(sys.argv[1]))", str(yaml_path)],
        )
    )
    jobs.append(
        (
            "python3 tomllib.load large.toml",
            [
                sys.executable,
                "-c",
                "import sys,tomllib; tomllib.load(open(sys.argv[1],'rb'))",
                str(toml_path),
            ],
        )
    )
    print(f"yaml {yaml_path.stat().st_size} bytes")
    print(f"toml {toml_path.stat().st_size} bytes")
    print(f"xml {xml_path.stat().st_size} bytes")
    print("| Command | Median time |")
    print("| --- | --- |")
    for label, cmd in jobs:
        ms = median_ms(cmd, args.runs)
        if ms is None:
            print(f"| `{label}` | failed |")
        else:
            print(f"| `{label}` | {ms:.2f} ms |")


def print_wave5(args: argparse.Namespace) -> None:
    ini_path = args.out / "large.ini"
    sqlite_path = args.out / "large.sqlite"
    parquet_path = args.out / "large.parquet"
    write_large_ini(ini_path)
    write_large_sqlite(sqlite_path)
    try:
        write_large_parquet(parquet_path)
    except Exception as exc:  # pragma: no cover - optional pyarrow
        print(f"parquet generation skipped: {exc}", file=sys.stderr)
        parquet_path = None

    jobs: list[tuple[str, list[str]]] = [
        ("drishti large.ini", [str(DRISHTI), "--plain", str(ini_path)]),
        ("drishti large.ini --all", [str(DRISHTI), "--all", "--plain", str(ini_path)]),
        ("cat large.ini", ["cat", str(ini_path)]),
        ("drishti large.sqlite", [str(DRISHTI), "--plain", str(sqlite_path)]),
        ("drishti large.sqlite --table events -n 20", [str(DRISHTI), "--plain", "--table", "events", "-n", "20", str(sqlite_path)]),
        (
            "sqlite3 large.sqlite .tables + first 20",
            ["sqlite3", str(sqlite_path), "SELECT name FROM sqlite_master; SELECT * FROM events LIMIT 20;"],
        ),
        (
            "python3 sqlite3 preview",
            [
                sys.executable,
                "-c",
                "import sqlite3,sys; c=sqlite3.connect(sys.argv[1]); print(c.execute('select * from events limit 20').fetchall())",
                str(sqlite_path),
            ],
        ),
    ]
    if tool_exists("less"):
        jobs.append(("less -E large.ini", ["less", "-E", str(ini_path)]))
    if tool_exists("crudini"):
        jobs.append(("crudini --get large.ini root name", ["crudini", "--get", str(ini_path), "root", "name"]))
    if parquet_path is not None:
        jobs.extend(
            [
                ("drishti large.parquet", [str(DRISHTI), "--plain", str(parquet_path)]),
                ("drishti large.parquet --all", [str(DRISHTI), "--all", "--plain", str(parquet_path)]),
                (
                    "python3 pyarrow read_table large.parquet",
                    [
                        sys.executable,
                        "-c",
                        "import sys,pyarrow.parquet as pq; pq.read_table(sys.argv[1])",
                        str(parquet_path),
                    ],
                ),
                (
                    "python3 pyarrow first 20",
                    [
                        sys.executable,
                        "-c",
                        "import sys,pyarrow.parquet as pq; print(pq.ParquetFile(sys.argv[1]).read_row_group(0).slice(0,20).to_pydict())",
                        str(parquet_path),
                    ],
                ),
            ]
        )
        try:
            import duckdb  # noqa: F401

            jobs.append(
                (
                    "python3 duckdb preview",
                    [
                        sys.executable,
                        "-c",
                        "import sys,duckdb; duckdb.sql(f\"select * from '{sys.argv[1]}' limit 20\").fetchall()",
                        str(parquet_path),
                    ],
                )
            )
        except Exception:
            pass

    print(f"ini {ini_path.stat().st_size} bytes")
    print(f"sqlite {sqlite_path.stat().st_size} bytes")
    if parquet_path is not None:
        print(f"parquet {parquet_path.stat().st_size} bytes")
    print("| Command | Wall ms | CPU ms | Peak RSS MiB |")
    print("| --- | --- | --- | --- |")
    for label, cmd in jobs:
        got = measure(cmd, args.runs)
        if got is None:
            print(f"| `{label}` | failed | failed | failed |")
        else:
            print(
                f"| `{label}` | {got['wall_ms']:.2f} | {got['cpu_ms']:.2f} | {got['rss_mib']:.2f} |"
            )


def write_large_audio(out: Path, seconds: int = 30) -> dict[str, Path]:
    wav_path = out / "large_src.wav"
    write_large_wav(wav_path, seconds=seconds, rate=44100)
    files = {
        "mp3": out / "large.mp3",
        "flac": out / "large.flac",
        "ogg": out / "large.ogg",
        "opus": out / "large.opus",
    }
    cmds = {
        "mp3": ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", str(wav_path), "-codec:a", "libmp3lame", "-b:a", "128k", str(files["mp3"])],
        "flac": ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", str(wav_path), "-codec:a", "flac", str(files["flac"])],
        "ogg": ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", str(wav_path), "-codec:a", "libvorbis", "-q:a", "4", str(files["ogg"])],
        "opus": ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", str(wav_path), "-codec:a", "libopus", "-b:a", "96k", str(files["opus"])],
    }
    written: dict[str, Path] = {}
    if not tool_exists("ffmpeg"):
        print("ffmpeg missing; wave 7 audio generation skipped", file=sys.stderr)
        return written
    for key, cmd in cmds.items():
        proc = subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True)
        if proc.returncode == 0 and files[key].exists():
            written[key] = files[key]
        else:
            print(f"{key} generation skipped: {proc.stderr.strip()}", file=sys.stderr)
    return written


def print_wave6(args: argparse.Namespace) -> None:
    arrow_path = args.out / "large.arrow"
    avro_path = args.out / "large.avro"
    wav_path = args.out / "large.wav"
    try:
        write_large_arrow(arrow_path)
    except Exception as exc:  # pragma: no cover - optional pyarrow
        print(f"arrow generation skipped: {exc}", file=sys.stderr)
        arrow_path = None
    try:
        write_large_avro(avro_path)
    except Exception as exc:  # pragma: no cover - optional fastavro
        print(f"avro generation skipped: {exc}", file=sys.stderr)
        avro_path = None
    write_large_wav(wav_path)

    jobs: list[tuple[str, list[str]]] = [
        ("drishti large.wav", [str(DRISHTI), "--plain", str(wav_path)]),
        (
            "python3 wave large.wav",
            [
                sys.executable,
                "-c",
                "import sys,wave; w=wave.open(sys.argv[1]); print(w.getparams())",
                str(wav_path),
            ],
        ),
    ]
    if tool_exists("ffprobe"):
        jobs.append(("ffprobe large.wav", ["ffprobe", "-hide_banner", str(wav_path)]))
    if tool_exists("soxi"):
        jobs.append(("soxi large.wav", ["soxi", str(wav_path)]))
    if tool_exists("mediainfo"):
        jobs.append(("mediainfo large.wav", ["mediainfo", str(wav_path)]))
    if arrow_path is not None:
        jobs.extend(
            [
                ("drishti large.arrow", [str(DRISHTI), "--plain", str(arrow_path)]),
                ("drishti large.arrow --all", [str(DRISHTI), "--all", "--plain", str(arrow_path)]),
                (
                    "python3 pyarrow first 20",
                    [
                        sys.executable,
                        "-c",
                        "import sys,pyarrow.ipc as ipc; r=ipc.open_file(sys.argv[1]); print(r.get_batch(0).slice(0,20).to_pydict())",
                        str(arrow_path),
                    ],
                ),
            ]
        )
        try:
            import duckdb  # noqa: F401

            jobs.append(
                (
                    "python3 duckdb arrow preview",
                    [
                        sys.executable,
                        "-c",
                        "import sys,duckdb; duckdb.sql(f\"select * from '{sys.argv[1]}' limit 20\").fetchall()",
                        str(arrow_path),
                    ],
                )
            )
        except Exception:
            pass
    if avro_path is not None:
        jobs.extend(
            [
                ("drishti large.avro", [str(DRISHTI), "--plain", str(avro_path)]),
                ("drishti large.avro --all", [str(DRISHTI), "--all", "--plain", str(avro_path)]),
                (
                    "python3 fastavro first 20",
                    [
                        sys.executable,
                        "-c",
                        "import sys,fastavro; r=fastavro.reader(open(sys.argv[1],'rb')); print([next(r) for _ in range(20)])",
                        str(avro_path),
                    ],
                ),
            ]
        )
        if tool_exists("avro-tools"):
            jobs.append(("avro-tools tojson large.avro", ["avro-tools", "tojson", str(avro_path)]))

    if arrow_path is not None:
        print(f"arrow {arrow_path.stat().st_size} bytes")
    if avro_path is not None:
        print(f"avro {avro_path.stat().st_size} bytes")
    print(f"wav {wav_path.stat().st_size} bytes")
    print("| Command | Wall ms | CPU ms | Peak RSS MiB |")
    print("| --- | --- | --- | --- |")
    for label, cmd in jobs:
        got = measure(cmd, args.runs)
        if got is None:
            print(f"| `{label}` | failed | failed | failed |")
        else:
            print(
                f"| `{label}` | {got['wall_ms']:.2f} | {got['cpu_ms']:.2f} | {got['rss_mib']:.2f} |"
            )


def print_wave7(args: argparse.Namespace) -> None:
    files = write_large_audio(args.out)
    jobs: list[tuple[str, list[str]]] = []
    for key, path in files.items():
        jobs.append((f"drishti large.{key} --no-preview", [str(DRISHTI), "--plain", "--no-preview", str(path)]))
        jobs.append((f"drishti large.{key}", [str(DRISHTI), "--plain", str(path)]))
        if tool_exists("ffprobe"):
            jobs.append((f"ffprobe large.{key}", ["ffprobe", "-hide_banner", str(path)]))
        if tool_exists("mediainfo"):
            jobs.append((f"mediainfo large.{key}", ["mediainfo", str(path)]))
        if tool_exists("exiftool"):
            jobs.append((f"exiftool large.{key}", ["exiftool", str(path)]))
        if tool_exists("soxi"):
            jobs.append((f"soxi large.{key}", ["soxi", str(path)]))
        jobs.append(
            (
                f"python3 mutagen large.{key}",
                [
                    sys.executable,
                    "-c",
                    "import sys,mutagen; f=mutagen.File(sys.argv[1]); print(getattr(f.info, 'length', None), getattr(f.info, 'sample_rate', None))",
                    str(path),
                ],
            )
        )
    for key, path in files.items():
        print(f"{key} {path.stat().st_size} bytes")
    print("| Command | Wall ms | CPU ms | Peak RSS MiB |")
    print("| --- | --- | --- | --- |")
    for label, cmd in jobs:
        got = measure(cmd, args.runs)
        if got is None:
            print(f"| `{label}` | failed | failed | failed |")
        else:
            print(
                f"| `{label}` | {got['wall_ms']:.2f} | {got['cpu_ms']:.2f} | {got['rss_mib']:.2f} |"
            )


def write_large_bmff(out: Path, seconds: int = 30) -> dict[str, Path]:
    wav_path = out / "large_src.wav"
    write_large_wav(wav_path, seconds=seconds, rate=44100)
    files = {
        "m4a": out / "large.m4a",
        "mp4": out / "large.mp4",
        "mov": out / "large.mov",
    }
    cmds = {
        "m4a": [
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
            "-i", str(wav_path), "-codec:a", "aac", "-b:a", "128k",
            "-metadata", "title=Drishti bench", str(files["m4a"]),
        ],
        "mp4": [
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
            "-f", "lavfi", "-i", f"testsrc=size=320x240:rate=24:duration={seconds}",
            "-f", "lavfi", "-i", f"sine=f=440:d={seconds}",
            "-codec:v", "libx264", "-pix_fmt", "yuv420p", "-codec:a", "aac",
            "-shortest", str(files["mp4"]),
        ],
        "mov": [
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
            "-f", "lavfi", "-i", f"testsrc=size=320x240:rate=24:duration={seconds}",
            "-codec:v", "mpeg4", str(files["mov"]),
        ],
    }
    written: dict[str, Path] = {}
    if not tool_exists("ffmpeg"):
        print("ffmpeg missing; wave 8 media generation skipped", file=sys.stderr)
        return written
    for key, cmd in cmds.items():
        proc = subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True)
        if proc.returncode == 0 and files[key].exists():
            written[key] = files[key]
        else:
            print(f"{key} generation skipped: {proc.stderr.strip()}", file=sys.stderr)
    return written


def print_wave8(args: argparse.Namespace) -> None:
    files = write_large_bmff(args.out)
    jobs: list[tuple[str, list[str]]] = []
    for key, path in files.items():
        jobs.append((f"drishti large.{key} --no-preview", [str(DRISHTI), "--plain", "--no-preview", str(path)]))
        jobs.append((f"drishti large.{key}", [str(DRISHTI), "--plain", str(path)]))
        if tool_exists("ffprobe"):
            jobs.append((f"ffprobe large.{key}", ["ffprobe", "-hide_banner", str(path)]))
        if tool_exists("mediainfo"):
            jobs.append((f"mediainfo large.{key}", ["mediainfo", str(path)]))
        if tool_exists("exiftool"):
            jobs.append((f"exiftool large.{key}", ["exiftool", str(path)]))
        if tool_exists("MP4Box"):
            jobs.append((f"MP4Box -info large.{key}", ["MP4Box", "-info", str(path)]))
        jobs.append(
            (
                f"python3 mutagen large.{key}",
                [
                    sys.executable,
                    "-c",
                    "import sys,mutagen; f=mutagen.File(sys.argv[1]); print(getattr(getattr(f, 'info', None), 'length', None))",
                    str(path),
                ],
            )
        )
    for key, path in files.items():
        print(f"{key} {path.stat().st_size} bytes")
    print("| Command | Wall ms | CPU ms | Peak RSS MiB |")
    print("| --- | --- | --- | --- |")
    for label, cmd in jobs:
        got = measure(cmd, args.runs)
        if got is None:
            print(f"| `{label}` | failed | failed | failed |")
        else:
            print(
                f"| `{label}` | {got['wall_ms']:.2f} | {got['cpu_ms']:.2f} | {got['rss_mib']:.2f} |"
            )


def write_large_ebml(out: Path, seconds: int = 30) -> dict[str, Path]:
    files = {
        "mkv": out / "large.mkv",
        "webm": out / "large.webm",
        "mka": out / "large.mka",
        "weba": out / "large.weba",
    }
    cmds = {
        "mkv": [
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
            "-f", "lavfi", "-i", f"testsrc=size=320x240:rate=24:duration={seconds}",
            "-f", "lavfi", "-i", f"sine=f=440:d={seconds}",
            "-codec:v", "libx264", "-pix_fmt", "yuv420p", "-codec:a", "aac",
            "-metadata", "title=Drishti bench", "-shortest", str(files["mkv"]),
        ],
        "webm": [
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
            "-f", "lavfi", "-i", f"testsrc=size=320x240:rate=24:duration={seconds}",
            "-f", "lavfi", "-i", f"sine=f=440:d={seconds}",
            "-codec:v", "libvpx-vp9", "-b:v", "250k", "-codec:a", "libopus",
            "-metadata", "title=Drishti bench", "-shortest", str(files["webm"]),
        ],
        "mka": [
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
            "-f", "lavfi", "-i", f"sine=f=440:d={seconds}",
            "-codec:a", "aac", "-f", "matroska", str(files["mka"]),
        ],
        "weba": [
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
            "-f", "lavfi", "-i", f"sine=f=440:d={seconds}",
            "-codec:a", "libopus", "-f", "webm", str(files["weba"]),
        ],
    }
    written: dict[str, Path] = {}
    if not tool_exists("ffmpeg"):
        print("ffmpeg missing; wave 9 media generation skipped", file=sys.stderr)
        return written
    for key, cmd in cmds.items():
        proc = subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True)
        if proc.returncode == 0 and files[key].exists():
            written[key] = files[key]
        else:
            print(f"{key} generation skipped: {proc.stderr.strip()}", file=sys.stderr)
    return written


def print_wave9(args: argparse.Namespace) -> None:
    files = write_large_ebml(args.out)
    jobs: list[tuple[str, list[str]]] = []
    for key, path in files.items():
        jobs.append((f"drishti large.{key} --no-preview", [str(DRISHTI), "--plain", "--no-preview", str(path)]))
        jobs.append((f"drishti large.{key}", [str(DRISHTI), "--plain", str(path)]))
        if tool_exists("ffprobe"):
            jobs.append((f"ffprobe large.{key}", ["ffprobe", "-hide_banner", str(path)]))
        if tool_exists("mediainfo"):
            jobs.append((f"mediainfo large.{key}", ["mediainfo", str(path)]))
        if tool_exists("exiftool"):
            jobs.append((f"exiftool large.{key}", ["exiftool", str(path)]))
        if tool_exists("mkvinfo"):
            jobs.append((f"mkvinfo large.{key}", ["mkvinfo", str(path)]))
        if tool_exists("mkvmerge"):
            jobs.append((f"mkvmerge -J large.{key}", ["mkvmerge", "-J", str(path)]))
    for key, path in files.items():
        print(f"{key} {path.stat().st_size} bytes")
    print("| Command | Wall ms | CPU ms | Peak RSS MiB |")
    print("| --- | --- | --- | --- |")
    for label, cmd in jobs:
        got = measure(cmd, args.runs)
        if got is None:
            print(f"| `{label}` | failed | failed | failed |")
        else:
            print(
                f"| `{label}` | {got['wall_ms']:.2f} | {got['cpu_ms']:.2f} | {got['rss_mib']:.2f} |"
            )


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--runs", type=int, default=5)
    parser.add_argument("--out", type=Path, default=Path("/tmp/drishti-wave5-bench"))
    parser.add_argument("--wave", choices=["4", "5", "6", "7", "8", "9", "all"], default="all")
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)

    if not DRISHTI.exists():
        print("build ./drishti first: blood build -o ./drishti", file=sys.stderr)
        return 1

    if args.wave in ("4", "all"):
        print_wave4(args)
    if args.wave in ("5", "all"):
        print_wave5(args)
    if args.wave in ("6", "all"):
        print_wave6(args)
    if args.wave in ("7", "all"):
        print_wave7(args)
    if args.wave in ("8", "all"):
        print_wave8(args)
    if args.wave in ("9", "all"):
        print_wave9(args)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
