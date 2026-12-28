#!/usr/bin/env python3
"""Generate small Wave 5 fixtures: INI, SQLite, and Parquet."""

from __future__ import annotations

import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def write_ini() -> None:
    (ROOT / "sample.ini").write_text(
        "; Drishti Wave 5 sample\n"
        "# hash comments are kept as comments in fallback only\n"
        "title = Drishti\n"
        "readonly = true\n"
        "\n"
        "[owner]\n"
        "name = N4 Labs\n"
        "city: Pune\n"
        "quoted = \"hello world\"\n"
        "single = 'wave5'\n"
        "\n"
        "[limits]\n"
        "ram = low\n"
        "startup = fast\n"
        "dup = first\n"
        "dup = second\n"
        "\n"
        "[owner]\n"
        "note = duplicate section shown faithfully\n"
        "\n"
        "[continue]\n"
        "line = first part \\\n"
        "    second part\n"
        "wrap = alpha\n"
        "    beta\n",
        encoding="utf-8",
    )
    (ROOT / "sample.cfg").write_text(
        "[server]\n"
        "host = 127.0.0.1\n"
        "port = 8080\n",
        encoding="utf-8",
    )
    (ROOT / "sample.desktop").write_text(
        "[Desktop Entry]\n"
        "Type=Application\n"
        "Name=Drishti\n"
        "Exec=drishti --gui %f\n",
        encoding="utf-8",
    )
    (ROOT / "malformed.ini").write_text(
        "[broken\n"
        "name = still-here\n"
        "this is not a key value line\n",
        encoding="utf-8",
    )
    (ROOT / "truncated.ini").write_text(
        "[owner]\n"
        'name = "unclosed\n',
        encoding="utf-8",
    )


def write_sqlite() -> None:
    db_path = ROOT / "sample.sqlite"
    if db_path.exists():
        db_path.unlink()
    con = sqlite3.connect(db_path)
    con.execute("PRAGMA page_size = 4096")
    con.execute("PRAGMA user_version = 7")
    con.execute("CREATE TABLE users (id INTEGER PRIMARY KEY, name TEXT, score REAL, active INTEGER)")
    con.execute("CREATE TABLE notes (id INTEGER PRIMARY KEY, body TEXT)")
    con.execute("CREATE INDEX users_name ON users(name)")
    con.execute("CREATE VIEW active_users AS SELECT id, name FROM users WHERE active = 1")
    con.execute(
        "CREATE TRIGGER users_ai AFTER INSERT ON users BEGIN SELECT 1; END"
    )
    con.executemany(
        "INSERT INTO users(name, score, active) VALUES (?, ?, ?)",
        [("Ada", 9.5, 1), ("Grace", 8.0, 1), ("Alan", 7.25, 0), ("Edsger", 9.0, 1)],
    )
    overflow = "X" * 12000
    con.execute("INSERT INTO notes(body) VALUES (?)", (overflow,))
    con.execute("INSERT INTO notes(body) VALUES (?)", ("short note",))
    con.commit()
    con.close()

    wide = ROOT / "sample_btree.sqlite"
    if wide.exists():
        wide.unlink()
    con = sqlite3.connect(wide)
    con.execute("PRAGMA page_size = 512")
    con.execute("CREATE TABLE items (id INTEGER PRIMARY KEY, label TEXT)")
    con.executemany(
        "INSERT INTO items(label) VALUES (?)",
        [(f"item-{i:04d}",) for i in range(400)],
    )
    con.commit()
    con.close()

    raw = (ROOT / "sample.sqlite").read_bytes()
    (ROOT / "truncated.sqlite").write_bytes(raw[:80])
    (ROOT / "corrupt.sqlite").write_bytes(b"SQLite format 3\x00" + b"\x00" * 40)


def write_parquet() -> None:
    import pyarrow as pa
    import pyarrow.parquet as pq

    table = pa.table(
        {
            "id": pa.array([1, 2, 3, 4], type=pa.int32()),
            "name": pa.array(["Ada", "Grace", "Ada", "Alan"]),
            "ok": pa.array([True, False, True, True]),
            "score": pa.array([9.5, 8.0, 9.5, 7.25], type=pa.float64()),
            "big": pa.array([10, 20, 30, 40], type=pa.int64()),
            "ratio": pa.array([0.5, 1.5, 2.5, 3.5], type=pa.float32()),
        }
    )
    pq.write_table(
        table,
        ROOT / "sample.parquet",
        compression="snappy",
        use_dictionary=True,
        write_statistics=True,
        data_page_version="1.0",
    )
    pq.write_table(
        table,
        ROOT / "sample_plain.parquet",
        compression="none",
        use_dictionary=False,
        write_statistics=True,
        data_page_version="1.0",
    )
    pq.write_table(
        table,
        ROOT / "sample_gzip.parquet",
        compression="gzip",
        use_dictionary=True,
        write_statistics=True,
        data_page_version="1.0",
    )
    pq.write_table(
        table,
        ROOT / "sample_zstd.parquet",
        compression="zstd",
        use_dictionary=True,
        write_statistics=True,
        data_page_version="1.0",
    )
    raw = (ROOT / "sample.parquet").read_bytes()
    (ROOT / "truncated.parquet").write_bytes(raw[:24])
    (ROOT / "corrupt.parquet").write_bytes(b"PAR1" + b"\x00" * 20 + b"PAR1")


def main() -> None:
    write_ini()
    write_sqlite()
    write_parquet()
    print("wrote Wave 5 fixtures under", ROOT)


if __name__ == "__main__":
    main()
