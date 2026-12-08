#!/usr/bin/env python3
"""Field-level diff of the 60 LME agents: after-ingestion dump vs live.

Read-only. Exports the compared columns from both databases (one row per
memory, joined on id in Python — the two DBs live in one server but Postgres
can't cross-DB join without fdw), then counts how many memory rows differ per
column. Writes memclaw_lme/fielddiff.json.
"""
from __future__ import annotations

import json
import os

import pg

AUDIT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
LME_AGENTS = list(json.load(open(os.path.join(
    os.path.dirname(__file__), "..", "..", "runs",
    "lme_caura_default_60q_answer2", "mem_counts.json"))).keys())

COLS = ["content_hash", "memory_type", "title", "summary", "weight", "status",
        "embedding_present", "ts_valid_start", "ts_valid_end", "observed_at",
        "deleted"]


def pull(db: str) -> dict:
    A = f"ARRAY[{pg.quote_list(LME_AGENTS)}]::text[]"
    sel = ("id, content_hash, memory_type, title, "
           "(metadata->>'summary') AS summary, weight, status, "
           "(embedding IS NOT NULL) AS embedding_present, "
           "ts_valid_start, ts_valid_end, observed_at, "
           "(deleted_at IS NOT NULL) AS deleted")
    rows = pg.psql_jsonl(db,
        f"SELECT row_to_json(t) FROM (SELECT {sel} FROM memories "
        f"WHERE agent_id = ANY({A})) t")
    out = {}
    for ln in rows:
        d = json.loads(ln)
        out[d["id"]] = d
    return out


def main():
    dump = pull(pg.DUMP_DB)
    live = pull(pg.LIVE_DB)
    ids = set(dump) | set(live)
    only_dump = sorted(set(dump) - set(live))
    only_live = sorted(set(live) - set(dump))
    common = set(dump) & set(live)

    diff = {c: 0 for c in COLS}
    examples = {c: [] for c in COLS}
    for i in common:
        a, b = dump[i], live[i]
        for c in COLS:
            if a.get(c) != b.get(c):
                diff[c] += 1
                if len(examples[c]) < 3:
                    examples[c].append({"id": i, "dump": a.get(c),
                                        "live": b.get(c)})

    # title/summary/weight completeness in dump vs live (non-deleted)
    def completeness(src):
        live_rows = [m for m in src.values() if not m["deleted"]]
        return {
            "rows": len(live_rows),
            "null_title": sum(1 for m in live_rows if m["title"] is None),
            "null_summary": sum(1 for m in live_rows if m["summary"] is None),
            "weight_default_0_5": sum(1 for m in live_rows
                                      if m["weight"] == 0.5),
        }

    result = {
        "agents": len(LME_AGENTS),
        "rows_dump": len(dump),
        "rows_live": len(live),
        "ids_only_in_dump": len(only_dump),
        "ids_only_in_live": len(only_live),
        "common_ids": len(common),
        "per_column_rows_differing": diff,
        "examples": examples,
        "label_completeness_dump": completeness(dump),
        "label_completeness_live": completeness(live),
    }
    json.dump(result, open(os.path.join(AUDIT, "memclaw_lme",
              "fielddiff.json"), "w"), indent=1)
    print(json.dumps({k: v for k, v in result.items() if k != "examples"},
                     indent=1))


if __name__ == "__main__":
    main()
