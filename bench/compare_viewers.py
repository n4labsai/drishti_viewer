#!/usr/bin/env python3
"""Generate large YAML/TOML/XML inputs and compare Drishti with common CLI tools."""

from __future__ import annotations

import argparse
import os
import shutil
import statistics
import subprocess
import sys
import time
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
DRISHTI = ROOT / "drishti"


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


def tool_exists(name: str) -> bool:
    return shutil.which(name) is not None


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--runs", type=int, default=5)
    parser.add_argument("--out", type=Path, default=Path("/tmp/drishti-wave4-bench"))
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)

    yaml_path = args.out / "large.yaml"
    toml_path = args.out / "large.toml"
    xml_path = args.out / "large.xml"
    write_large_yaml(yaml_path)
    write_large_toml(toml_path)
    write_large_xml(xml_path)

    if not DRISHTI.exists():
        print("build ./drishti first: blood build -o ./drishti", file=sys.stderr)
        return 1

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
    if tool_exists("batcat"):
        jobs.append(("batcat --paging=never large.yaml", ["batcat", "--paging=never", str(yaml_path)]))
    elif tool_exists("bat"):
        jobs.append(("bat --paging=never large.yaml", ["bat", "--paging=never", str(yaml_path)]))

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
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
