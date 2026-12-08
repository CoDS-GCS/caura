"""Shared Postgres access for the MemClaw audit.

Read-only helpers that run SQL inside the live Caura DB container
(`caura-db-1`) via `docker exec`. No host libpq / psycopg dependency.

Two logical databases live in that one Postgres server:
  * ``caura``             - the LIVE store (never written by this audit)
  * ``caura_dump_audit``  - a throwaway restore of the LongMemEval
                            after-ingestion dump
                            (runs/lme_caura_default_60q_INVALID_retrieval0/
                             memory_dump.sql.gz), used only for dump-vs-live
                            comparison. Created by restore_dump.sh.

Everything here is SELECT-only.
"""
from __future__ import annotations

import subprocess

CONTAINER = "caura-db-1"
DB_USER = "caura"
LIVE_DB = "caura"
DUMP_DB = "caura_dump_audit"


def psql(db: str, sql: str, *, field_sep: str = "\x1f") -> list[list[str]]:
    """Run SQL, return rows as lists of string cells (tuples-only, unaligned)."""
    out = subprocess.run(
        [
            "docker", "exec", "-i", CONTAINER,
            "psql", "-U", DB_USER, "-d", db,
            "-tA", "-F", field_sep, "-c", sql,
        ],
        capture_output=True, text=True, check=True,
    ).stdout
    rows = []
    for line in out.split("\n"):
        if line == "":
            continue
        rows.append(line.split(field_sep))
    return rows


def psql_jsonl(db: str, sql: str) -> list[str]:
    """Run a ``SELECT row_to_json(t) ...`` query, return one JSON string per row.

    ``row_to_json`` escapes embedded newlines as ``\\n`` inside string values,
    so psql ``-tA`` emits exactly one valid JSON object per physical line.
    """
    out = subprocess.run(
        ["docker", "exec", "-i", CONTAINER, "psql", "-U", DB_USER, "-d", db,
         "-tA", "-c", sql],
        capture_output=True, text=True, check=True,
    ).stdout
    return [ln for ln in out.split("\n") if ln != ""]


def scalar(db: str, sql: str) -> str | None:
    rows = psql(db, sql)
    return rows[0][0] if rows else None


def count(db: str, sql_where_table: str) -> int:
    """`sql_where_table` is e.g. "memories WHERE agent_id='x'"."""
    v = scalar(db, f"SELECT count(*) FROM {sql_where_table}")
    return int(v) if v is not None else 0


def columns(db: str, table: str) -> list[tuple[str, str]]:
    rows = psql(
        db,
        "SELECT column_name, data_type FROM information_schema.columns "
        f"WHERE table_schema='public' AND table_name='{table}' "
        "ORDER BY ordinal_position",
    )
    return [(r[0], r[1]) for r in rows]


def all_tables(db: str) -> list[str]:
    rows = psql(
        db,
        "SELECT tablename FROM pg_tables WHERE schemaname='public' "
        "ORDER BY tablename",
    )
    return [r[0] for r in rows]


def pk_cols(db: str, table: str) -> list[str]:
    rows = psql(db, f"""
      SELECT a.attname
      FROM pg_index i
      JOIN pg_attribute a ON a.attrelid=i.indrelid AND a.attnum=ANY(i.indkey)
      WHERE i.indrelid='public.{table}'::regclass AND i.indisprimary
      ORDER BY a.attnum
    """)
    return [r[0] for r in rows]


def fkeys(db: str, table: str) -> list[str]:
    """Return 'col -> ref_table(ref_col)' strings."""
    rows = psql(db, f"""
      SELECT conname,
             pg_get_constraintdef(c.oid)
      FROM pg_constraint c
      WHERE c.conrelid='public.{table}'::regclass AND c.contype='f'
      ORDER BY conname
    """)
    out = []
    for r in rows:
        # pg_get_constraintdef: FOREIGN KEY (col) REFERENCES t(col) ...
        defn = r[1]
        out.append(defn.replace("FOREIGN KEY ", "").strip())
    return out


def quote_list(vals: list[str]) -> str:
    return ",".join("'" + v.replace("'", "''") + "'" for v in vals)
