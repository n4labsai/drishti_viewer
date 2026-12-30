#!/usr/bin/env python3
"""Generate large inputs and compare Drishti with common CLI tools."""

from __future__ import annotations

import argparse
import os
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
FORCE_PROCESS_RSS = False
RSS_METHOD_USED = "wait4+vmhwm"
TABLE_RSS: list[float] = []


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


def fmt_metric(value: float | None) -> str:
    if value is None:
        return "n/a"
    return f"{value:.2f}"


def print_measure_row(label: str, got: dict[str, float | None] | None) -> None:
    if got is None:
        print(f"| `{label}` | failed | failed | failed |")
        return
    if got["rss_mib"] is not None:
        TABLE_RSS.append(got["rss_mib"])
    print(
        f"| `{label}` | {fmt_metric(got['wall_ms'])} | {fmt_metric(got['cpu_ms'])} | {fmt_metric(got['rss_mib'])} |"
    )


def self_cgroup_dir() -> Path | None:
    try:
        text = Path("/proc/self/cgroup").read_text(encoding="utf-8")
    except OSError:
        return None
    for line in text.splitlines():
        if line.startswith("0::"):
            rel = line.split(":", 2)[-1].lstrip("/")
            path = Path("/sys/fs/cgroup") / rel if rel else Path("/sys/fs/cgroup")
            if path.exists():
                return path
    return None


def read_cgroup_bytes(group: Path, name: str) -> int | None:
    path = group / name
    if not path.exists():
        return None
    try:
        return int(path.read_text(encoding="utf-8").strip())
    except (OSError, ValueError):
        return None


def parent_cgroup_baseline_mib() -> float | None:
    group = self_cgroup_dir()
    if group is None:
        return None
    raw = read_cgroup_bytes(group, "memory.current")
    if raw is None or raw <= 0:
        raw = read_cgroup_bytes(group, "memory.peak")
    if raw is None or raw <= 0:
        return None
    return raw / (1024.0 * 1024.0)


def cgroup_peak_writable(group: Path) -> bool:
    peak = group / "memory.peak"
    if not peak.exists():
        return False
    try:
        peak.write_text("0\n", encoding="utf-8")
    except OSError:
        return False
    return True


def choose_rss_method(*, created_child: bool, peak_writable: bool, force_process: bool = False) -> str:
    if force_process:
        return "wait4+vmhwm"
    if created_child and peak_writable:
        return "cgroup-child-peak"
    return "wait4+vmhwm"


def rss_table_suspect(values: list[float], baseline_mib: float | None) -> bool:
    cleaned = [v for v in values if v is not None]
    if len(cleaned) >= 3:
        rounded = {round(v, 2) for v in cleaned}
        if len(rounded) == 1:
            return True
    if baseline_mib is not None:
        for value in cleaned:
            if value > baseline_mib:
                return True
    return False


def create_command_cgroup() -> Path | None:
    parent = self_cgroup_dir()
    if parent is None:
        return None
    child = parent / f"drishti-cmd-{os.getpid()}-{time.time_ns()}"
    try:
        child.mkdir()
    except OSError:
        return None
    if not (child / "memory.peak").exists() or not cgroup_peak_writable(child):
        try:
            child.rmdir()
        except OSError:
            pass
        return None
    return child


def destroy_command_cgroup(group: Path | None) -> None:
    if group is None:
        return
    try:
        group.rmdir()
    except OSError:
        return


def cgroup_peak_mib(group: Path | None) -> float | None:
    if group is None:
        return None
    raw = read_cgroup_bytes(group, "memory.peak")
    if raw is None or raw <= 0:
        return None
    return raw / (1024.0 * 1024.0)


def print_rss_footer() -> None:
    print(f"Peak RSS method: {RSS_METHOD_USED}")
    TABLE_RSS.clear()


def run_measure_table(jobs: list[tuple[str, list[str]]], runs: int) -> None:
    global FORCE_PROCESS_RSS, RSS_METHOD_USED
    TABLE_RSS.clear()
    rows: list[tuple[str, dict[str, float | None] | None]] = []
    for label, cmd in jobs:
        rows.append((label, measure(cmd, runs)))
    baseline = parent_cgroup_baseline_mib()
    values = [got["rss_mib"] for _label, got in rows if got is not None and got["rss_mib"] is not None]
    if rss_table_suspect(values, baseline) and not FORCE_PROCESS_RSS:
        FORCE_PROCESS_RSS = True
        RSS_METHOD_USED = "wait4+vmhwm"
        rows = [(label, measure(cmd, runs)) for label, cmd in jobs]
        print("Peak RSS sanity guard: repeated or ambient values discarded; remeasured with wait4+vmhwm")
    for label, got in rows:
        print_measure_row(label, got)
    print_rss_footer()


def proc_vmhwm_kb(pid: int) -> int | None:
    try:
        text = Path(f"/proc/{pid}/status").read_text(encoding="utf-8")
    except OSError:
        return None
    for line in text.splitlines():
        if line.startswith("VmHWM:"):
            parts = line.split()
            if len(parts) >= 2:
                try:
                    return int(parts[1])
                except ValueError:
                    return None
    return None


def proc_tree_pids(pid: int) -> list[int]:
    found = [pid]
    try:
        kids = Path(f"/proc/{pid}/task/{pid}/children").read_text(encoding="utf-8").split()
    except OSError:
        kids = []
    for kid in kids:
        try:
            found.extend(proc_tree_pids(int(kid)))
        except ValueError:
            continue
    return found


def proc_tree_hwm_kb(pid: int) -> int:
    peak = 0
    for member in proc_tree_pids(pid):
        hwm = proc_vmhwm_kb(member)
        if hwm is not None and hwm > peak:
            peak = hwm
    return peak


def wait4_child(cmd: list[str], cgroup: Path | None = None) -> tuple[int, float | None, float | None]:
    proc = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    if cgroup is not None:
        try:
            (cgroup / "cgroup.procs").write_text(f"{proc.pid}\n", encoding="utf-8")
        except OSError:
            pass
    sampled_kb = 0
    saw_child = False
    status = 0
    ru = None
    while True:
        members = proc_tree_pids(proc.pid)
        if len(members) > 1:
            saw_child = True
        hwm = 0
        for member in members:
            got = proc_vmhwm_kb(member)
            if got is not None and got > hwm:
                hwm = got
        if hwm > sampled_kb:
            sampled_kb = hwm
        try:
            pid, status, ru = os.wait4(proc.pid, os.WNOHANG)
        except ChildProcessError:
            proc.wait()
            rss = sampled_kb / 1024.0 if sampled_kb > 0 else None
            return proc.returncode or 1, None, rss
        if pid != 0:
            break
    if os.WIFEXITED(status):
        code = os.WEXITSTATUS(status)
    elif os.WIFSIGNALED(status):
        code = 128 + os.WTERMSIG(status)
    else:
        code = 1
    proc.returncode = code
    cpu = None
    rss = sampled_kb / 1024.0 if sampled_kb > 0 else None
    if ru is not None:
        cpu_ms = (ru.ru_utime + ru.ru_stime) * 1000.0
        cpu = cpu_ms if cpu_ms > 0 else None
        wait_kb = float(ru.ru_maxrss)
        if saw_child and wait_kb > sampled_kb:
            rss = wait_kb / 1024.0
        elif rss is None and wait_kb > 0:
            rss = wait_kb / 1024.0
    return code, cpu, rss


def gnu_time_child(cmd: list[str]) -> tuple[int, float | None, float | None] | None:
    if not Path(TIME_BIN).exists():
        return None
    proc = subprocess.run(
        [TIME_BIN, "-f", "%U %S %M", *cmd],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.PIPE,
        text=True,
    )
    lines = [ln for ln in proc.stderr.strip().splitlines() if ln.strip()]
    if not lines:
        return proc.returncode, None, None
    parts = lines[-1].split()
    if len(parts) < 3:
        return proc.returncode, None, None
    cpu = (float(parts[0]) + float(parts[1])) * 1000.0
    rss = float(parts[2]) / 1024.0
    return proc.returncode, (cpu if cpu > 0 else None), (rss if rss > 0 else None)


def measure_once(cmd: list[str]) -> tuple[int, float, float | None, float | None]:
    global RSS_METHOD_USED
    child = None if FORCE_PROCESS_RSS else create_command_cgroup()
    method = choose_rss_method(
        created_child=child is not None,
        peak_writable=child is not None,
        force_process=FORCE_PROCESS_RSS,
    )
    RSS_METHOD_USED = method
    start = time.perf_counter()
    code, cpu, rss = wait4_child(cmd, child)
    elapsed = (time.perf_counter() - start) * 1000.0
    if method == "cgroup-child-peak":
        cgroup_rss = cgroup_peak_mib(child)
        baseline = parent_cgroup_baseline_mib()
        if cgroup_rss is not None and (baseline is None or cgroup_rss <= baseline):
            rss = cgroup_rss
        else:
            RSS_METHOD_USED = "wait4+vmhwm"
    destroy_command_cgroup(child)
    if cpu is None or rss is None:
        timed = gnu_time_child(cmd)
        if timed is not None:
            t_code, t_cpu, t_rss = timed
            if code == 0:
                code = t_code
            if cpu is None:
                cpu = t_cpu
            if rss is None:
                rss = t_rss
                RSS_METHOD_USED = "gnu-time"
    return code, elapsed, cpu, rss


def measure(cmd: list[str], runs: int) -> dict[str, float | None] | None:
    walls: list[float] = []
    cpus: list[float] = []
    rss: list[float] = []
    cpu_missing = False
    rss_missing = False
    for _ in range(runs):
        code, elapsed, cpu, peak = measure_once(cmd)
        if code != 0:
            return None
        walls.append(elapsed)
        if cpu is None:
            cpu_missing = True
        else:
            cpus.append(cpu)
        if peak is None:
            rss_missing = True
        else:
            rss.append(peak)
    return {
        "wall_ms": statistics.median(walls),
        "cpu_ms": None if cpu_missing or not cpus else statistics.median(cpus),
        "rss_mib": None if rss_missing or not rss else statistics.median(rss),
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
    run_measure_table(jobs, args.runs)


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
    run_measure_table(jobs, args.runs)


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
    run_measure_table(jobs, args.runs)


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
    run_measure_table(jobs, args.runs)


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
    run_measure_table(jobs, args.runs)


def write_large_archives(out: Path) -> dict[str, Path]:
    import io
    import tarfile
    import gzip

    files = {
        "tar": out / "large.tar",
        "tar.gz": out / "large.tar.gz",
        "tar.zst": out / "large.tar.zst",
        "gz": out / "large.log.gz",
        "zst": out / "large.log.zst",
    }
    tar_path = files["tar"]
    with tarfile.open(tar_path, "w") as tf:
        payload = b"drishti wave 10 bench payload\n" * 32
        for i in range(4000):
            info = tarfile.TarInfo(name=f"files/item-{i:04d}.txt")
            info.size = len(payload)
            tf.addfile(info, io.BytesIO(payload))
    gz_tar = files["tar.gz"]
    with tar_path.open("rb") as src, gzip.open(gz_tar, "wb") as dst:
        while True:
            chunk = src.read(1 << 20)
            if not chunk:
                break
            dst.write(chunk)
    log = out / "large.log"
    with log.open("wb") as fh:
        line = b"2026-12-30 INFO drishti archive bench log line\n"
        for _ in range(200_000):
            fh.write(line)
    with log.open("rb") as src, gzip.open(files["gz"], "wb") as dst:
        dst.write(src.read())
    if tool_exists("zstd"):
        subprocess.run(["zstd", "-q", "-f", str(tar_path), "-o", str(files["tar.zst"])], check=False)
        subprocess.run(["zstd", "-q", "-f", str(log), "-o", str(files["zst"])], check=False)
    written: dict[str, Path] = {}
    for key, path in files.items():
        if path.exists():
            written[key] = path
    return written


def print_wave10(args: argparse.Namespace) -> None:
    files = write_large_archives(args.out)
    jobs: list[tuple[str, list[str]]] = []
    mapping = [
        ("tar", "large.tar"),
        ("tar.gz", "large.tar.gz"),
        ("tar.zst", "large.tar.zst"),
        ("gz", "large.log.gz"),
        ("zst", "large.log.zst"),
    ]
    for key, label in mapping:
        path = files.get(key)
        if path is None:
            continue
        jobs.append((f"drishti {label}", [str(DRISHTI), "--plain", str(path)]))
        jobs.append((f"drishti {label} --all", [str(DRISHTI), "--plain", "--all", str(path)]))
        if key in ("tar", "tar.gz", "tar.zst") and tool_exists("tar"):
            jobs.append((f"tar -tvf {label}", ["tar", "-tvf", str(path)]))
        if key in ("tar", "tar.gz", "tar.zst") and tool_exists("bsdtar"):
            jobs.append((f"bsdtar -tvf {label}", ["bsdtar", "-tvf", str(path)]))
        if key in ("tar", "tar.gz", "tar.zst") and tool_exists("7z"):
            jobs.append((f"7z l {label}", ["7z", "l", str(path)]))
        if key in ("tar", "tar.gz") :
            jobs.append(
                (
                    f"python -m tarfile -l {label}",
                    [sys.executable, "-m", "tarfile", "-l", str(path)],
                )
            )
        if key in ("gz", "tar.gz") and tool_exists("gzip"):
            jobs.append((f"gzip -l {label}", ["gzip", "-l", str(path)]))
        if key == "gz" and tool_exists("zcat"):
            jobs.append((f"zcat {label} | head", ["bash", "-lc", f"zcat {path} | head"]))
        if key in ("zst", "tar.zst") and tool_exists("zstd"):
            jobs.append((f"zstd -l {label}", ["zstd", "-l", str(path)]))
        if key == "zst" and tool_exists("zstdcat"):
            jobs.append((f"zstdcat {label} | head", ["bash", "-lc", f"zstdcat {path} | head"]))
        elif key == "zst" and tool_exists("zstd"):
            jobs.append((f"zstd -dc {label} | head", ["bash", "-lc", f"zstd -dc {path} | head"]))
    for key, path in files.items():
        print(f"{key} {path.stat().st_size} bytes")
    print("| Command | Wall ms | CPU ms | Peak RSS MiB |")
    print("| --- | --- | --- | --- |")
    run_measure_table(jobs, args.runs)


def write_large_wave11(out: Path) -> dict[str, Path]:
    import io
    import tarfile

    files = {
        "7z": out / "large.7z",
        "rar": out / "large.rar",
        "tar.xz": out / "large.tar.xz",
        "tar.bz2": out / "large.tar.bz2",
        "xz": out / "large.log.xz",
        "bz2": out / "large.log.bz2",
    }
    tar_path = out / "large_wave11.tar"
    with tarfile.open(tar_path, "w") as tf:
        payload = b"drishti wave 11 bench payload\n" * 32
        for i in range(4000):
            info = tarfile.TarInfo(name=f"files/item-{i:04d}.txt")
            info.size = len(payload)
            tf.addfile(info, io.BytesIO(payload))
    log = out / "large_wave11.log"
    with log.open("wb") as fh:
        line = b"2026-12-30 INFO drishti archive bench log line\n"
        for _ in range(200_000):
            fh.write(line)
    src_dir = out / "wave11_src"
    src_dir.mkdir(exist_ok=True)
    (src_dir / "files").mkdir(exist_ok=True)
    payload = b"drishti wave 11 bench payload\n" * 32
    for i in range(400):
        (src_dir / "files" / f"item-{i:04d}.txt").write_bytes(payload)
    if tool_exists("7z"):
        subprocess.run(["7z", "a", "-t7z", "-mx=5", str(files["7z"]), "files"], cwd=src_dir, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=False)
    if tool_exists("rar"):
        subprocess.run(["rar", "a", "-idq", "-r", str(files["rar"]), "files"], cwd=src_dir, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=False)
    if tool_exists("xz"):
        subprocess.run(["xz", "-c", str(tar_path)], stdout=files["tar.xz"].open("wb"), check=False)
        subprocess.run(["xz", "-c", str(log)], stdout=files["xz"].open("wb"), check=False)
    if tool_exists("bzip2"):
        subprocess.run(["bzip2", "-c", str(tar_path)], stdout=files["tar.bz2"].open("wb"), check=False)
        subprocess.run(["bzip2", "-c", str(log)], stdout=files["bz2"].open("wb"), check=False)
    written: dict[str, Path] = {}
    for key, path in files.items():
        if path.exists() and path.stat().st_size > 0:
            written[key] = path
    written["tar"] = tar_path
    return written


def print_wave11(args: argparse.Namespace) -> None:
    files = write_large_wave11(args.out)
    jobs: list[tuple[str, list[str]]] = []
    mapping = [
        ("7z", "large.7z"),
        ("rar", "large.rar"),
        ("tar.xz", "large.tar.xz"),
        ("tar.bz2", "large.tar.bz2"),
        ("xz", "large.log.xz"),
        ("bz2", "large.log.bz2"),
    ]
    for key, label in mapping:
        path = files.get(key)
        if path is None:
            continue
        jobs.append((f"drishti {label}", [str(DRISHTI), "--plain", str(path)]))
        jobs.append((f"drishti {label} --all", [str(DRISHTI), "--plain", "--all", str(path)]))
        if key == "7z" and tool_exists("7z"):
            jobs.append((f"7z l {label}", ["7z", "l", str(path)]))
        if key == "rar":
            if tool_exists("unrar"):
                jobs.append((f"unrar l {label}", ["unrar", "l", str(path)]))
            elif tool_exists("rar"):
                jobs.append((f"rar l {label}", ["rar", "l", str(path)]))
            if tool_exists("bsdtar"):
                jobs.append((f"bsdtar -tvf {label}", ["bsdtar", "-tvf", str(path)]))
        if key in ("tar.xz", "tar.bz2"):
            if tool_exists("tar"):
                jobs.append((f"tar -tvf {label}", ["tar", "-tvf", str(path)]))
            if tool_exists("bsdtar"):
                jobs.append((f"bsdtar -tvf {label}", ["bsdtar", "-tvf", str(path)]))
            jobs.append(
                (
                    f"python -m tarfile -l {label}",
                    [sys.executable, "-m", "tarfile", "-l", str(path)],
                )
            )
        if key in ("xz", "tar.xz") and tool_exists("xz"):
            jobs.append((f"xz -l {label}", ["xz", "-l", str(path)]))
        if key == "xz" and tool_exists("xz"):
            jobs.append((f"xz -dc {label} | head", ["bash", "-lc", f"xz -dc {path} | head"]))
        if key == "bz2" and tool_exists("bzcat"):
            jobs.append((f"bzcat {label} | head", ["bash", "-lc", f"bzcat {path} | head"]))
        elif key == "bz2" and tool_exists("bzip2"):
            jobs.append((f"bzip2 -dc {label} | head", ["bash", "-lc", f"bzip2 -dc {path} | head"]))
    for key, path in files.items():
        print(f"{key} {path.stat().st_size} bytes")
    print("| Command | Wall ms | CPU ms | Peak RSS MiB |")
    print("| --- | --- | --- | --- |")
    run_measure_table(jobs, args.runs)


def write_large_wave12(out: Path) -> dict[str, Path]:
    from PIL import Image

    files = {
        "svg": out / "large.svg",
        "bmp": out / "large.bmp",
        "tif": out / "large.tif",
        "ico": out / "large.ico",
        "webp": out / "large.webp",
        "avif": out / "large.avif",
        "heic": out / "large.heic",
    }
    svg = ['<?xml version="1.0"?>', '<svg xmlns="http://www.w3.org/2000/svg" width="800" height="600" viewBox="0 0 800 600">', "<title>Drishti bench</title>"]
    for i in range(400):
        svg.append(f'<rect x="{i % 40 * 20}" y="{i // 40 * 15}" width="18" height="13" fill="#336699"/>')
        svg.append(f"<text x='4' y='12'>item-{i}</text>")
    svg.append("</svg>")
    files["svg"].write_text("\n".join(svg) + "\n", encoding="utf-8")
    img = Image.new("RGB", (800, 600), (30, 90, 160))
    px = img.load()
    for y in range(600):
        for x in range(800):
            px[x, y] = ((x * 3) % 256, (y * 5) % 256, (x + y) % 256)
    img.save(files["bmp"], format="BMP")
    img.save(files["tif"], format="TIFF", compression="tiff_lzw")
    img.resize((256, 256)).save(files["ico"], format="ICO", sizes=[(16, 16), (32, 32), (256, 256)])
    img.save(files["webp"], format="WEBP", quality=80)
    jpg = out / "large_wave12.jpg"
    img.save(jpg, format="JPEG", quality=85)
    subprocess.run(["heif-enc", "-q", "50", "-o", str(files["avif"]), str(jpg)], check=False, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    subprocess.run(["heif-enc", "-q", "50", "-o", str(files["heic"]), str(jpg)], check=False, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    written: dict[str, Path] = {}
    for key, path in files.items():
        if path.exists() and path.stat().st_size > 0:
            written[key] = path
    return written


def print_wave12(args: argparse.Namespace) -> None:
    files = write_large_wave12(args.out)
    jobs: list[tuple[str, list[str]]] = []
    for key, path in files.items():
        jobs.append((f"drishti large.{key} --no-preview", [str(DRISHTI), "--plain", "--no-preview", str(path)]))
        jobs.append((f"drishti large.{key}", [str(DRISHTI), "--plain", str(path)]))
        if tool_exists("identify"):
            jobs.append((f"identify large.{key}", ["identify", str(path)]))
        if tool_exists("exiftool"):
            jobs.append((f"exiftool large.{key}", ["exiftool", str(path)]))
        if tool_exists("ffprobe"):
            jobs.append((f"ffprobe large.{key}", ["ffprobe", "-hide_banner", str(path)]))
        jobs.append(
            (
                f"python PIL large.{key}",
                [
                    sys.executable,
                    "-c",
                    "from PIL import Image; import sys; im=Image.open(sys.argv[1]); im.load(); print(im.size)",
                    str(path),
                ],
            )
        )
    for key, path in files.items():
        print(f"{key} {path.stat().st_size} bytes")
    print("| Command | Wall ms | CPU ms | Peak RSS MiB |")
    print("| --- | --- | --- | --- |")
    run_measure_table(jobs, args.runs)


def write_large_wave13(out: Path) -> dict[str, Path]:
    files = {
        "ttf": out / "large.ttf",
        "elf": out / "large.elf",
        "ics": out / "large.ics",
        "eml": out / "large.eml",
        "mbox": out / "large.mbox",
        "avi": out / "large.avi",
        "aac": out / "large.aac",
        "bin": out / "large.bin",
        "arrow": out / "large_zstd.arrow",
    }
    font_src = Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf")
    if font_src.exists():
        files["ttf"].write_bytes(font_src.read_bytes())
    else:
        sample = ROOT / "fixtures" / "sample.ttf"
        files["ttf"].write_bytes(sample.read_bytes())
    elf_src = Path("/bin/ls")
    if elf_src.exists():
        files["elf"].write_bytes(elf_src.read_bytes())
    else:
        files["elf"].write_bytes((ROOT / "fixtures" / "sample.elf").read_bytes())
    ics = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//Drishti//bench//EN"]
    for i in range(400):
        ics.extend(
            [
                "BEGIN:VEVENT",
                f"UID:bench-{i}@drishti",
                "DTSTAMP:20260301T120000Z",
                f"DTSTART:20260315T{i % 24:02d}0000Z",
                f"DTEND:20260315T{(i + 1) % 24:02d}0000Z",
                f"SUMMARY:Bench event {i}",
                "LOCATION:Lab",
                "END:VEVENT",
            ]
        )
    ics.append("END:VCALENDAR")
    files["ics"].write_text("\r\n".join(ics) + "\r\n", encoding="utf-8")
    body = "Bench body line for Drishti wave 13.\n" * 200
    files["eml"].write_text(
        "From: Bench <bench@example.com>\r\n"
        "To: Reader <reader@example.com>\r\n"
        "Subject: Wave 13 bench mail\r\n"
        "Date: Sun, 15 Mar 2026 09:00:00 -0400\r\n"
        "MIME-Version: 1.0\r\n"
        "Content-Type: text/plain; charset=utf-8\r\n"
        "\r\n" + body,
        encoding="utf-8",
    )
    chunks = []
    for i in range(200):
        chunks.append(
            "From bench@example.com Sun Mar 15 09:00:00 2026\n"
            "From: Bench <bench@example.com>\n"
            "Subject: Message {i}\n"
            "Date: Sun, 15 Mar 2026 09:00:00 -0400\n"
            "\n"
            "Body {i}\n".format(i=i)
        )
    files["mbox"].write_text("".join(chunks), encoding="utf-8")
    files["bin"].write_bytes(bytes(range(256)) * 400)
    if tool_exists("ffmpeg"):
        subprocess.run(
            [
                "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
                "-f", "lavfi", "-i", "testsrc=size=320x240:rate=24:duration=2",
                "-f", "lavfi", "-i", "sine=f=440:d=2",
                "-c:v", "mpeg4", "-c:a", "pcm_s16le", str(files["avi"]),
            ],
            check=False,
        )
        subprocess.run(
            [
                "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
                "-f", "lavfi", "-i", "sine=f=440:d=3",
                "-c:a", "aac", "-f", "adts", str(files["aac"]),
            ],
            check=False,
        )
    try:
        import pyarrow as pa
        import pyarrow.ipc as ipc

        table = pa.table(
            {
                "id": pa.array(range(50_000), type=pa.int32()),
                "name": pa.array([f"row-{i}" for i in range(50_000)]),
            }
        )
        sink = pa.BufferOutputStream()
        with ipc.new_file(sink, table.schema, options=ipc.IpcWriteOptions(compression="zstd")) as writer:
            writer.write_table(table)
        files["arrow"].write_bytes(sink.getvalue().to_pybytes())
    except Exception as exc:
        print(f"arrow zstd bench skipped: {exc}", file=sys.stderr)
    written: dict[str, Path] = {}
    for key, path in files.items():
        if path.exists() and path.stat().st_size > 0:
            written[key] = path
    return written


def print_wave13(args: argparse.Namespace) -> None:
    files = write_large_wave13(args.out)
    jobs: list[tuple[str, list[str]]] = []
    for key, path in files.items():
        jobs.append((f"drishti large.{key} --no-preview", [str(DRISHTI), "--plain", "--no-preview", str(path)]))
        jobs.append((f"drishti large.{key}", [str(DRISHTI), "--plain", str(path)]))
        if key == "ttf":
            if tool_exists("fc-scan"):
                jobs.append((f"fc-scan large.{key}", ["fc-scan", str(path)]))
            if tool_exists("otfinfo"):
                jobs.append((f"otfinfo -i large.{key}", ["otfinfo", "-i", str(path)]))
        if key == "elf" and tool_exists("readelf"):
            jobs.append((f"readelf -h -l -d large.{key}", ["readelf", "-h", "-l", "-d", str(path)]))
        if key in ("avi", "aac") and tool_exists("ffprobe"):
            jobs.append((f"ffprobe large.{key}", ["ffprobe", "-hide_banner", str(path)]))
        if key == "eml":
            jobs.append(
                (
                    "python email large.eml",
                    [sys.executable, "-c", "import email,sys; m=email.message_from_bytes(open(sys.argv[1],'rb').read()); print(m['subject'])", str(path)],
                )
            )
        if key == "mbox":
            jobs.append(
                (
                    "python mailbox large.mbox",
                    [sys.executable, "-c", "import mailbox,sys; b=mailbox.mbox(sys.argv[1]); print(len(b))", str(path)],
                )
            )
        if key == "ics":
            jobs.append(
                (
                    "python icalendar large.ics",
                    [
                        sys.executable,
                        "-c",
                        "import sys\n"
                        "try:\n"
                        " import icalendar\n"
                        "except Exception:\n"
                        " raise SystemExit(0)\n"
                        "cal=icalendar.Calendar.from_ical(open(sys.argv[1],'rb').read())\n"
                        "print(sum(1 for _ in cal.walk('VEVENT')))\n",
                        str(path),
                    ],
                )
            )
        if key == "bin" and tool_exists("hexdump"):
            jobs.append((f"hexdump -C -n 256 large.{key}", ["hexdump", "-C", "-n", "256", str(path)]))
        elif key == "bin" and tool_exists("od"):
            jobs.append((f"od -Ax -tx1 -N 256 large.{key}", ["od", "-Ax", "-tx1", "-N", "256", str(path)]))
    for key, path in files.items():
        print(f"{key} {path.stat().st_size} bytes")
    print("| Command | Wall ms | CPU ms | Peak RSS MiB |")
    print("| --- | --- | --- | --- |")
    run_measure_table(jobs, args.runs)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--runs", type=int, default=5)
    parser.add_argument("--out", type=Path, default=Path("/tmp/drishti-wave5-bench"))
    parser.add_argument("--wave", choices=["4", "5", "6", "7", "8", "9", "10", "11", "12", "13", "all"], default="all")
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
    if args.wave in ("10", "all"):
        print_wave10(args)
    if args.wave in ("11", "all"):
        print_wave11(args)
    if args.wave in ("12", "all"):
        print_wave12(args)
    if args.wave in ("13", "all"):
        print_wave13(args)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
