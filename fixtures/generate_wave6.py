#!/usr/bin/env python3
"""Generate small Wave 6 fixtures: Arrow/Feather, Avro, and WAV."""

from __future__ import annotations

import json
import math
import struct
import wave
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def write_arrow() -> None:
    import pyarrow as pa
    import pyarrow.feather as feather
    import pyarrow.ipc as ipc

    table = pa.Table.from_arrays(
        [
            pa.array([1, 2, 3, 4], type=pa.int32()),
            pa.array(["Ada", "Grace", "Alan", "Edsger"]),
            pa.array([True, False, True, True]),
            pa.array([1.5, 2.25, 3.0, 4.5]),
            pa.array([["a"], ["b", "c"], [], ["d"]], type=pa.list_(pa.string())),
            pa.array(
                [{"k": "x", "v": 1}, {"k": "y", "v": 2}, {"k": "z", "v": 3}, {"k": "w", "v": 4}],
                type=pa.struct([("k", pa.string()), ("v", pa.int32())]),
            ),
            pa.array(["red", "blue", "red", "green"]).dictionary_encode(),
            pa.array([b"\x00\x01", b"xy", None, b"zz"], type=pa.binary()),
        ],
        names=["id", "name", "ok", "score", "tags", "meta", "color", "blob"],
    )
    sink = pa.BufferOutputStream()
    with ipc.new_file(sink, table.schema) as writer:
        writer.write_table(table)
    (ROOT / "sample.arrow").write_bytes(sink.getvalue().to_pybytes())

    sink = pa.BufferOutputStream()
    with ipc.new_file(sink, table.schema) as writer:
        writer.write_table(table.slice(0, 2))
        writer.write_table(table.slice(2, 2))
    (ROOT / "sample_batches.arrow").write_bytes(sink.getvalue().to_pybytes())

    sink = pa.BufferOutputStream()
    with ipc.new_stream(sink, table.schema) as writer:
        writer.write_table(table)
    (ROOT / "sample.arrows").write_bytes(sink.getvalue().to_pybytes())

    feather.write_feather(table, ROOT / "sample.feather", compression="uncompressed")

    try:
        sink = pa.BufferOutputStream()
        with ipc.new_file(sink, table.schema, options=ipc.IpcWriteOptions(compression="lz4")) as writer:
            writer.write_table(table)
        (ROOT / "sample_lz4.arrow").write_bytes(sink.getvalue().to_pybytes())
    except Exception as exc:  # pragma: no cover - optional codec
        print(f"lz4 arrow skipped: {exc}")

    (ROOT / "sample_feather_v1.feather").write_bytes(b"FEA1" + b"\x00" * 28 + b"FEA1")
    (ROOT / "truncated.arrow").write_bytes(b"ARROW1\x00\x00")
    (ROOT / "corrupt.arrow").write_bytes(b"ARROW1\x00\x00" + b"\xff" * 32 + b"ARROW1")


def _avro_long(n: int) -> bytes:
    n = (n << 1) ^ (n >> 63)
    out = bytearray()
    while True:
        b = n & 0x7F
        n >>= 7
        if n:
            out.append(b | 0x80)
        else:
            out.append(b)
            break
    return bytes(out)


def write_avro() -> None:
    import fastavro

    schema = {
        "type": "record",
        "name": "Person",
        "fields": [
            {"name": "id", "type": "int"},
            {"name": "name", "type": "string"},
            {"name": "ok", "type": "boolean"},
            {"name": "score", "type": ["null", "double"]},
            {"name": "color", "type": {"type": "enum", "name": "Color", "symbols": ["RED", "BLUE", "GREEN"]}},
            {"name": "tags", "type": {"type": "array", "items": "string"}},
            {"name": "attrs", "type": {"type": "map", "values": "int"}},
            {"name": "uid", "type": {"type": "fixed", "name": "Uid", "size": 4}},
            {"name": "birthday", "type": {"type": "int", "logicalType": "date"}},
            {"name": "seen", "type": {"type": "long", "logicalType": "timestamp-millis"}},
            {"name": "amount", "type": {"type": "bytes", "logicalType": "decimal", "precision": 8, "scale": 2}},
        ],
    }
    records = [
        {
            "id": 1,
            "name": "Ada",
            "ok": True,
            "score": 1.5,
            "color": "RED",
            "tags": ["math", "code"],
            "attrs": {"n": 7},
            "uid": b"\x01\x02\x03\x04",
            "birthday": 100,
            "seen": 1_700_000_000_000,
            "amount": b"\x01\x02",
        },
        {
            "id": 2,
            "name": "Grace",
            "ok": False,
            "score": None,
            "color": "BLUE",
            "tags": [],
            "attrs": {},
            "uid": b"\xaa\xbb\xcc\xdd",
            "birthday": 200,
            "seen": 1_700_000_100_000,
            "amount": b"\x03\x04",
        },
        {
            "id": 3,
            "name": "Alan",
            "ok": True,
            "score": 3.0,
            "color": "GREEN",
            "tags": ["logic"],
            "attrs": {"n": 1, "m": 2},
            "uid": b"\x00\x00\x00\x01",
            "birthday": 300,
            "seen": 1_700_000_200_000,
            "amount": b"\x00\x10",
        },
    ]
    parsed = fastavro.parse_schema(schema)
    with (ROOT / "sample.avro").open("wb") as fh:
        fastavro.writer(fh, parsed, records, codec="null")
    with (ROOT / "sample_deflate.avro").open("wb") as fh:
        fastavro.writer(fh, parsed, records, codec="deflate")
    try:
        with (ROOT / "sample_snappy.avro").open("wb") as fh:
            fastavro.writer(fh, parsed, records, codec="snappy")
    except Exception as exc:  # pragma: no cover
        print(f"snappy avro skipped: {exc}")

    (ROOT / "truncated.avro").write_bytes(b"Obj\x01")
    (ROOT / "corrupt.avro").write_bytes(b"Obj\x01" + b"\xff" * 24)
    # Valid magic + empty metadata map + truncated sync
    (ROOT / "malformed.avro").write_bytes(b"Obj\x01" + _avro_long(0) + b"short")
    (ROOT / "sample_schema.json").write_text(json.dumps(schema, indent=2) + "\n", encoding="utf-8")


def write_wav() -> None:
    path = ROOT / "sample.wav"
    rate = 8000
    n = 800
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(rate)
        frames = bytearray()
        for i in range(n):
            sample = int(16000 * math.sin(2 * math.pi * 440 * i / rate))
            frames += struct.pack("<h", sample)
        wf.writeframes(bytes(frames))

    # Inject a LIST/INFO chunk and a cue chunk after fmt for tag viewing.
    raw = path.read_bytes()
    info = _info_chunk({"INAM": "Drishti tone", "IART": "N4 Labs"})
    cue = b"cue " + struct.pack("<II", 4, 0)
    # Rebuild RIFF with extra chunks before data.
    if raw[0:4] != b"RIFF" or raw[8:12] != b"WAVE":
        raise RuntimeError("wave writer produced unexpected header")
    # Find data chunk
    data_at = raw.find(b"data")
    body = raw[12:data_at] + info + cue + raw[data_at:]
    rebuilt = b"RIFF" + struct.pack("<I", 4 + len(body)) + b"WAVE" + body
    path.write_bytes(rebuilt)

    stereo = ROOT / "sample_stereo.wav"
    with wave.open(str(stereo), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(8000)
        frames = bytearray()
        for i in range(200):
            left = int(12000 * math.sin(2 * math.pi * 220 * i / 8000))
            right = int(8000 * math.sin(2 * math.pi * 330 * i / 8000))
            frames += struct.pack("<hh", left, right)
        wf.writeframes(bytes(frames))

    # Minimal IEEE float WAV
    float_path = ROOT / "sample_float.wav"
    samples = [math.sin(2 * math.pi * i / 32) for i in range(64)]
    data = b"".join(struct.pack("<f", s) for s in samples)
    fmt = struct.pack("<HHIIHH", 3, 1, 8000, 8000 * 4, 4, 32)
    chunk = b"fmt " + struct.pack("<I", len(fmt)) + fmt + b"data" + struct.pack("<I", len(data)) + data
    float_path.write_bytes(b"RIFF" + struct.pack("<I", 4 + len(chunk)) + b"WAVE" + chunk)

    (ROOT / "truncated.wav").write_bytes(b"RIFF\x24\x00\x00\x00WAVE")
    (ROOT / "corrupt.wav").write_bytes(b"RIFF\xff\xff\xff\xffWAVEfmt ")
    # RF64 stub with ds64 + fmt + tiny data
    ds64 = b"ds64" + struct.pack("<I", 28) + struct.pack("<QQQI", 72, 8, 2, 0)
    fmt = struct.pack("<HHIIHH", 1, 1, 8000, 16000, 2, 16)
    data = struct.pack("<hh", 0, 1000)
    rf64_body = b"WAVE" + ds64 + b"fmt " + struct.pack("<I", 16) + fmt + b"data" + struct.pack("<I", 0xFFFFFFFF) + data
    (ROOT / "sample_rf64.wav").write_bytes(b"RF64" + struct.pack("<I", 0xFFFFFFFF) + rf64_body)


def _info_chunk(tags: dict[str, str]) -> bytes:
    payload = b"INFO"
    for key, value in tags.items():
        raw = value.encode("ascii") + b"\x00"
        if len(raw) % 2:
            raw += b"\x00"
        payload += key.encode("ascii") + struct.pack("<I", len(value) + 1) + raw
    if len(payload) % 2:
        payload += b"\x00"
    return b"LIST" + struct.pack("<I", len(payload)) + payload


def main() -> None:
    write_arrow()
    write_avro()
    write_wav()
    print("wrote wave 6 fixtures")


if __name__ == "__main__":
    main()
