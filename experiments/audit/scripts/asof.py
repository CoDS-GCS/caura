#!/usr/bin/env python3
"""Reconstruct the LongMemEval store as answer2 saw it (2026-11-26 04:17-04:23).

Read-only. For the 60 LME agents, derive each memory's status AS OF the answer
window from created_at / status_changed_at / deleted_at (the only history we
have is the LATEST status change, so pre-window state before a post-window
change is taken to be 'active' — the state MemClaw's contradiction/lifecycle
workers flip away from — and that assumption is flagged).

Window (manifest.json started_utc / ended_utc):
  start = 2026-11-26T04:17:28Z   end = 2026-11-26T04:23:18Z

Outputs (to memclaw_lme/):
  asof_summary.json   store-wide as-of counts, in-window changes, graph size
  asof_status.json    {memory_id: {current, as_of, ...}} for given agents
"""
from __future__ import annotations

import json
import os
import sys

import pg

AUDIT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
START = "2026-11-26 04:17:28+00"
END = "2026-11-26 04:23:18+00"

LME_AGENTS = list(json.load(open(os.path.join(
    os.path.dirname(__file__), "..", "..", "runs",
    "lme_caura_default_60q_answer2", "mem_counts.json"))).keys())


def agent_array(agents):
    return f"ARRAY[{pg.quote_list(agents)}]::text[]"


def asof_case(alias="m") -> str:
    """SQL CASE giving the as-of status for one memory row."""
    return f"""
      CASE
        WHEN {alias}.created_at > TIMESTAMPTZ '{END}' THEN 'absent_not_created'
        WHEN {alias}.deleted_at IS NOT NULL
             AND {alias}.deleted_at <= TIMESTAMPTZ '{END}' THEN 'absent_deleted'
        WHEN {alias}.status_changed_at IS NULL
             OR {alias}.status_changed_at <= TIMESTAMPTZ '{START}'
             THEN {alias}.status
        WHEN {alias}.status_changed_at > TIMESTAMPTZ '{END}'
             THEN 'active'  -- pre-change (assumed)
        ELSE 'CHANGED_IN_WINDOW'
      END
    """


def main():
    agents = sys.argv[1].split(",") if len(sys.argv) > 1 else LME_AGENTS
    A = agent_array(LME_AGENTS)

    # store-wide as-of status counts
    rows = pg.psql(pg.LIVE_DB, f"""
      SELECT {asof_case('m')} AS asof, count(*)
      FROM memories m WHERE m.agent_id = ANY({A})
      GROUP BY 1 ORDER BY 2 DESC
    """)
    asof_counts = {r[0].strip(): int(r[1]) for r in rows}

    # current status counts (for comparison)
    rows = pg.psql(pg.LIVE_DB, f"""
      SELECT CASE WHEN deleted_at IS NOT NULL THEN 'deleted' ELSE status END, count(*)
      FROM memories WHERE agent_id = ANY({A}) GROUP BY 1 ORDER BY 2 DESC
    """)
    current_counts = {r[0]: int(r[1]) for r in rows}

    # changed in window
    changed = pg.count(pg.LIVE_DB, f"""memories WHERE agent_id = ANY({A})
        AND status_changed_at > TIMESTAMPTZ '{START}'
        AND status_changed_at <= TIMESTAMPTZ '{END}'""")
    deleted_in_window = pg.count(pg.LIVE_DB, f"""memories WHERE agent_id = ANY({A})
        AND deleted_at > TIMESTAMPTZ '{START}'
        AND deleted_at <= TIMESTAMPTZ '{END}'""")
    updated_in_window = pg.count(pg.LIVE_DB, f"""memories WHERE agent_id = ANY({A})
        AND status_changed_at > TIMESTAMPTZ '{START}'""")

    # entity graph at answer time: entities created before END (entities has
    # created_at; relations / memory_entity_links have NO timestamp column).
    FL = f"ARRAY[{pg.quote_list(LME_AGENTS)}]::text[]"
    ents_asof = pg.count(pg.LIVE_DB,
        f"entities WHERE fleet_id = ANY({FL}) AND created_at <= TIMESTAMPTZ '{END}'")
    ents_live = pg.count(pg.LIVE_DB, f"entities WHERE fleet_id = ANY({FL})")
    # relations/links: approximate the as-of size via relations whose evidence
    # memory existed, but there is no creation ts -> report live + caveat.
    rel_live = pg.count(pg.LIVE_DB, f"relations WHERE fleet_id = ANY({FL})")
    link_live = pg.count(pg.LIVE_DB,
        f"memory_entity_links WHERE memory_id IN (SELECT id FROM memories WHERE agent_id = ANY({A}))")

    summary = {
        "window": {"start": START, "end": END,
                   "source": "manifest.json started_utc/ended_utc"},
        "asof_status_counts": asof_counts,
        "current_status_counts": current_counts,
        "changed_status_in_window": changed,
        "deleted_in_window": deleted_in_window,
        "total_status_changes_after_window_start": updated_in_window,
        "store_frozen_claim_holds": (changed == 0 and deleted_in_window == 0),
        "entity_graph_at_answer": {
            "entities_created_before_end": ents_asof,
            "entities_live": ents_live,
            "relations_live_no_ts": rel_live,
            "links_live_no_ts": link_live,
            "note": "relations and memory_entity_links carry no created_at; "
                    "only entities can be time-filtered. The entity boost at "
                    "answer time used the graph built by the 02:00 nightly "
                    "entity-link pass plus write-time extraction up to 04:23.",
        },
        "method": "as-of from created_at/status_changed_at/deleted_at; "
                  "pre-window state before a post-window change assumed active.",
    }
    json.dump(summary, open(os.path.join(AUDIT, "memclaw_lme",
              "asof_summary.json"), "w"), indent=1)

    # per-memory map for the audited agents
    AA = agent_array(agents)
    recs = pg.psql_jsonl(pg.LIVE_DB, f"""
      SELECT row_to_json(t) FROM (
        SELECT id,
          status AS current_status,
          (deleted_at IS NOT NULL) AS deleted,
          created_at, status_changed_at, deleted_at,
          ({asof_case('memories')}) AS as_of_status,
          (status_changed_at > TIMESTAMPTZ '{START}'
           AND status_changed_at <= TIMESTAMPTZ '{END}') AS changed_in_window
        FROM memories WHERE agent_id = ANY({AA})
      ) t
    """)
    status_map = {}
    for ln in recs:
        d = json.loads(ln)
        status_map[d["id"]] = {
            "current": d["current_status"],
            "as_of": (d["as_of_status"] or "").strip(),
            "deleted": d["deleted"],
            "status_changed_at": d["status_changed_at"],
            "created_at": d["created_at"],
            "changed_in_window": d["changed_in_window"],
        }
    json.dump(status_map, open(os.path.join(AUDIT, "memclaw_lme",
              "asof_status.json"), "w"), indent=1)

    print("asof_summary:", json.dumps(summary, indent=1))
    print(f"asof_status.json: {len(status_map)} memories "
          f"for {len(agents)} agents")


if __name__ == "__main__":
    main()
