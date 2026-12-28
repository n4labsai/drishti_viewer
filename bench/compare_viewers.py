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
            parts = proc.stderr.strip().split()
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


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--runs", type=int, default=5)
    parser.add_argument("--out", type=Path, default=Path("/tmp/drishti-wave5-bench"))
    parser.add_argument("--wave", choices=["4", "5", "all"], default="all")
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)

    if not DRISHTI.exists():
        print("build ./drishti first: blood build -o ./drishti", file=sys.stderr)
        return 1

    if args.wave in ("4", "all"):
        print_wave4(args)
    if args.wave in ("5", "all"):
        print_wave5(args)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
