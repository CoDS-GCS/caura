#!/usr/bin/env python3
"""Export a MemClaw store to JSONL (one row per line) + schema.md + facts.json.

Read-only. Reads the LIVE db (`caura`) and, when present, the restored
after-ingestion dump (`caura_dump_audit`). Never writes to either.

Usage:
  export_store.py locomo --out <dir>
  export_store.py lme    --out <dir> --agents lmeo-71017277[,lmeo-...]

Scoping
  Each agent is isolated by agent_id and by fleet_id:
    * LoCoMo:  agent_id = fleet_id = 'locomo-conv-0'
    * LME:     fleet_id == agent_id (one fleet per question agent)
  tenant_id='default' is SHARED across the LoCoMo agent and all 60 LME agents,
  so tenant-only tables cannot be attributed to one store; they are reported
  with their whole-DB count and marked 'shared-tenant (not dumped)'.

Opaque columns
  `embedding`/`name_embedding` (pgvector) and `search_vector` (tsvector) are
  emitted as presence flags (`*_present`, plus `embedding_dim`) instead of raw
  values, to keep the JSONL small enough for git and because the audit cites
  the memory's *content/status/dates*, not the vector itself.
"""
from __future__ import annotations

import argparse
import json
import os
import sys

import pg

# --- how each table is scoped to a store's agents -------------------------
# AGENT : WHERE agent_id = ANY(agents)
# FLEET : WHERE fleet_id = ANY(fleets)
# MEMID : WHERE memory_id IN (agent memory ids)
# REVID : recall_candidate - WHERE recall_event_id IN (agent recall events)
# RELID : relation_evidence - WHERE memory_id IN (agent memory ids)
# SHARED: tenant-only or global - not attributable to one store (count only)
SCOPE = {
    "memories": "AGENT",
    "agents": "AGENT",
    "agent_activity_digests": "AGENT",
    "agent_sessions": "AGENT",
    "agent_tombstones": "AGENT",
    "audit_log": "AGENT",
    "baton_recipient": "AGENT",
    "dedup_reviews": "AGENT",
    "documents": "AGENT",
    "llm_usage_minutes": "AGENT",
    "memory_correction_recipient": "AGENT",
    "memory_exposure": "AGENT",
    "memory_origins": "AGENT",
    "recall_event": "AGENT",
    "session_traces": "AGENT",
    "value_usage_minutes": "AGENT",
    "entities": "FLEET",
    "relations": "FLEET",
    "memory_conflicts": "FLEET",
    "analysis_reports": "FLEET",
    "fleet_nodes": "FLEET",
    "forge_rejected_fingerprints": "FLEET",
    "keystone_fetches": "FLEET",
    "background_model_work": "MEMID",
    "background_task_log": "MEMID",
    "memory_correction": "MEMID",
    "memory_derivations": "MEMID",
    "memory_entity_links": "MEMID",
    "memory_projections": "MEMID",
    "memory_reuse": "MEMID",
    "recall_candidate": "REVID",
    "relation_evidence": "RELID",
    # everything else -> SHARED (tenant-only / global)
}

VECTOR_COLS = {"embedding", "name_embedding"}
TSV_COLS = {"search_vector"}


def mem_subquery(agents: list[str]) -> str:
    return f"SELECT id FROM memories WHERE agent_id = ANY(ARRAY[{pg.quote_list(agents)}]::text[])"


def where_for(table: str, agents: list[str], fleets: list[str]) -> str | None:
    scope = SCOPE.get(table, "SHARED")
    a = f"ARRAY[{pg.quote_list(agents)}]::text[]"
    f = f"ARRAY[{pg.quote_list(fleets)}]::text[]"
    if scope == "AGENT":
        return f"agent_id = ANY({a})"
    if scope == "FLEET":
        return f"fleet_id = ANY({f})"
    if scope == "MEMID":
        return f"memory_id IN ({mem_subquery(agents)})"
    if scope == "REVID":
        return (f"recall_event_id IN (SELECT id FROM recall_event "
                f"WHERE agent_id = ANY({a}))")
    if scope == "RELID":
        return f"memory_id IN ({mem_subquery(agents)})"
    return None  # SHARED


def select_list(db: str, table: str) -> str:
    cols = pg.columns(db, table)
    parts = []
    for name, dtype in cols:
        if name in VECTOR_COLS:
            parts.append(f"({name} IS NOT NULL) AS {name}_present")
            if name == "embedding":
                parts.append(f"vector_dims({name}) AS embedding_dim")
        elif name in TSV_COLS or dtype == "tsvector":
            parts.append(f"({name} IS NOT NULL) AS {name}_present")
        elif dtype == "bytea":
            parts.append(f"encode({name},'hex') AS {name}")
        else:
            parts.append(name)
    return ", ".join(parts)


def order_for(db: str, table: str) -> str:
    cols = {c for c, _ in pg.columns(db, table)}
    for c in ("created_at", "ts", "started_at", "seq", "id"):
        if c in cols:
            return f" ORDER BY {c}"
    return ""


def export_table(db: str, table: str, where: str, out_path: str) -> int:
    sel = select_list(db, table)
    sql = (f"SELECT row_to_json(t) FROM (SELECT {sel} FROM {table} "
           f"WHERE {where}{order_for(db, table)}) t")
    lines = pg.psql_jsonl(db, sql)
    with open(out_path, "w") as fh:
        for ln in lines:
            fh.write(ln + "\n")
    return len(lines)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("store", choices=["locomo", "lme"])
    ap.add_argument("--out", required=True)
    ap.add_argument("--agents", default="")
    args = ap.parse_args()

    if args.store == "locomo":
        agents = ["locomo-conv-0"]
        fleets = ["locomo-conv-0"]
        has_dump = False
        store_name = "LoCoMo conv 0"
    else:
        agents = [a for a in args.agents.split(",") if a]
        fleets = agents  # LME: fleet_id == agent_id
        has_dump = True
        store_name = "LongMemEval 60q"

    dump_dir = os.path.join(args.out, "dump")
    os.makedirs(dump_dir, exist_ok=True)
    tables = pg.all_tables(pg.LIVE_DB)

    facts = {
        "store": store_name,
        "agents": agents,
        "live_db": pg.LIVE_DB,
        "dump_db": pg.DUMP_DB if has_dump else None,
        "tables": {},
        "exported_files": {},
    }

    for table in tables:
        where = where_for(table, agents, fleets)
        scope = SCOPE.get(table, "SHARED")
        rec = {"scope": scope}
        # row counts (scoped) live + dump
        if where is not None:
            rec["live_rows"] = pg.count(pg.LIVE_DB, f"{table} WHERE {where}")
            if has_dump:
                rec["dump_rows"] = pg.count(pg.DUMP_DB, f"{table} WHERE {where}")
        else:
            # shared/global: report whole-db totals, do not attribute
            rec["live_rows_wholedb"] = pg.count(pg.LIVE_DB, table)
            if has_dump:
                rec["dump_rows_wholedb"] = pg.count(pg.DUMP_DB, table)
        facts["tables"][table] = rec

        # export JSONL only for scoped, non-empty tables, from LIVE
        if where is not None and rec.get("live_rows", 0) > 0:
            fn = f"{table}.live.jsonl"
            n = export_table(pg.LIVE_DB, table, where,
                             os.path.join(dump_dir, fn))
            facts["exported_files"][fn] = n
            # also export from the dump for the three core comparison tables
            if has_dump and table in ("memories", "entities",
                                      "memory_entity_links", "relations"):
                if rec.get("dump_rows", 0) > 0:
                    fnd = f"{table}.dump.jsonl"
                    nd = export_table(pg.DUMP_DB, table, where,
                                      os.path.join(dump_dir, fnd))
                    facts["exported_files"][fnd] = nd

    # whole-store LME per-table counts (both dbs), independent of agent scope
    if has_dump:
        facts["wholestore_lme"] = {}
        AG = "agent_id LIKE 'lmeo-%'"
        for table in tables:
            scope = SCOPE.get(table, "SHARED")
            try:
                if scope == "AGENT":
                    w = AG
                elif scope == "FLEET":
                    w = "fleet_id LIKE 'lmeo-%'"
                elif scope in ("MEMID", "RELID"):
                    w = f"memory_id IN (SELECT id FROM memories WHERE {AG})"
                elif scope == "REVID":
                    w = (f"recall_event_id IN (SELECT id FROM recall_event "
                         f"WHERE {AG})")
                else:
                    w = None
                if w is None:
                    live = pg.count(pg.LIVE_DB, table)
                    dump = pg.count(pg.DUMP_DB, table)
                    facts["wholestore_lme"][table] = {
                        "scope": "shared/global", "live_wholedb": live,
                        "dump_wholedb": dump}
                else:
                    live = pg.count(pg.LIVE_DB, f"{table} WHERE {w}")
                    dump = pg.count(pg.DUMP_DB, f"{table} WHERE {w}")
                    facts["wholestore_lme"][table] = {
                        "scope": scope, "live": live, "dump": dump}
            except Exception as e:  # pragma: no cover
                facts["wholestore_lme"][table] = {"error": str(e)}

    with open(os.path.join(args.out, "facts.json"), "w") as fh:
        json.dump(facts, fh, indent=1)
    print(f"[{store_name}] exported "
          f"{len(facts['exported_files'])} JSONL files to {dump_dir}")
    print(f"facts.json -> {os.path.join(args.out, 'facts.json')}")


if __name__ == "__main__":
    sys.exit(main())
