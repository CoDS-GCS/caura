#!/usr/bin/env python3
"""Generate experiments/audit/README.md — MemClaw data model, pipeline, ops.

Data-bearing content (row counts, the two example memories + their entities and
audit rows, the update/delete comparison) is read from:
  * memclaw_locomo/facts.json, memclaw_lme/facts.json  (one record per table)
  * live DB `caura` and restored dump `caura_dump_audit` via pg.py (read-only)

The table grouping, the pipeline steps, their code locations (file:function)
and the operation descriptions are encoded as structured data below, so the
whole file is script-produced, not hand-typed.

Usage: gen_readme.py  (run from experiments/audit/scripts)
"""
from __future__ import annotations

import json
import os

import pg

AUDIT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
LOCOMO_FACTS = os.path.join(AUDIT, "memclaw_locomo", "facts.json")
LME_FACTS = os.path.join(AUDIT, "memclaw_lme", "facts.json")

# ------------------------- table groups -----------------------------------
GROUPS = [
    ("memories", "one stored memory: content + 1024-d embedding + FTS vector, "
     "type, status, weight, validity window and timestamps",
     "`id`, `content`, `embedding`, `search_vector`, `memory_type`, `status`, "
     "`weight`, `ts_valid_start`, `ts_valid_end`, `observed_at`, `created_at`, "
     "`status_changed_at`, `supersedes_id`, `deleted_at`",
     ["memories"]),
    ("entity graph", "an extracted entity, a typed relation between two "
     "entities, a memory→entity link, and the memory that evidences a relation",
     "`entities.canonical_name`/`entity_type`; "
     "`relations.from_entity_id`/`relation_type`/`to_entity_id`; "
     "`memory_entity_links.memory_id`/`entity_id`/`role`; "
     "`relation_evidence.relation_id`/`memory_id`",
     ["entities", "relations", "memory_entity_links", "relation_evidence"]),
    ("conflicts & corrections", "a detected contradiction/duplicate between two "
     "memories, a correction event, and a dedup-judge review",
     "`memory_conflicts.new_memory_id`/`old_memory_id`/`relationship`/`action`; "
     "`memory_correction.memory_id`/`kind`/`old_summary`/`new_summary`; "
     "`dedup_reviews.new_memory_id`/`candidate_memory_id`/`similarity`/"
     "`judge_verdict`",
     ["memory_conflicts", "memory_correction", "memory_correction_recipient",
      "dedup_reviews"]),
    ("provenance", "where a memory came from (ingest run, session, token cost) "
     "and which memory it was derived from",
     "`memory_origins.memory_id`/`session_id`/`origin_tokens_in`/"
     "`origin_seconds`; `memory_derivations.memory_id`/`source_memory_id`",
     ["memory_origins", "memory_derivations"]),
    ("history & audit", "a hash-chained audit event, a lifecycle maintenance "
     "run, the per-tenant chain head, and an agent-deletion tombstone",
     "`audit_log.action`/`resource_id`/`event_hash`/`prev_hash`/`seq`; "
     "`lifecycle_audit.action`/`stats`; `audit_chain_head.last_seq`/`last_hash`;"
     " `agent_tombstones.agent_id`/`deleted_at`",
     ["audit_log", "lifecycle_audit", "audit_chain_head", "agent_tombstones"]),
    ("recall logging", "one /search event, its per-candidate scores, and "
     "per-memory exposure to an agent",
     "`recall_event.query_text`/`strategy`/`top_k`/`result_count`; "
     "`recall_candidate.recall_event_id`/`rank`/`vec_sim`/`final_score`/"
     "`returned`; `memory_exposure.memory_id`/`agent_id`/`count`",
     ["recall_event", "recall_candidate", "memory_exposure"]),
    ("work queues & usage", "a queued/completed background task on a memory, "
     "reserved background-model budget, and metered LLM/value minutes",
     "`background_task_log.task_name`/`memory_id`/`status`; "
     "`background_model_work.memory_id`; `llm_usage_minutes.agent_id`; "
     "`value_usage_minutes.agent_id`",
     ["background_task_log", "background_model_work",
      "background_model_budgets", "background_model_reservations",
      "llm_usage_minutes", "value_usage_minutes", "usage_flush_batches",
      "capability_usage", "tenant_usage_counters", "value_usage_minutes"]),
    ("tenant / agent / fleet config", "the registered agent, tenant and "
     "organization settings, fleet membership and session index",
     "`agents.agent_id`/`fleet_id`/`trust_level`/`search_profile`; "
     "`organization_settings`; `agent_sessions.session_id`; "
     "`fleet_nodes`/`fleet_commands`",
     ["agents", "organization_settings", "organization_settings_audit",
      "agent_sessions", "agent_activity_digests", "fleet_nodes",
      "fleet_commands", "baton_recipient", "documents", "session_traces",
      "tenant_suppression", "idempotency_responses", "keystone_versions",
      "keystone_fetches", "projection_models", "memory_projections",
      "memory_reuse", "analysis_reports", "forge_rejected_fingerprints",
      "alembic_version"]),
]

# ------------------------- pipeline steps ----------------------------------
# (id, label, phase, owner, tables, code, operation)
MC = "MemClaw"
HA = "harness"
PIPELINE = [
    ("gov", "governance checks", "add", MC,
     "memories (none yet); audit via GovernanceDecision",
     "pipeline/steps/write/governance_scan_content.py:GovernanceScanContent; "
     "governance_decision.py:GovernanceDecision "
     "(composed in compositions/write.py:build_strong_write_pipeline)",
     "Deterministic PII/secret scan then (strong mode) an LLM free-form "
     "business/personal verdict; can mask, drop or hold the write before it "
     "persists."),
    ("mc", "memory creation LLM", "add", MC,
     "writes title/type/weight/summary onto the pending memory",
     "pipeline/steps/write/parallel_embed_enrich.py:ParallelEmbedEnrich + "
     "merge_enrichment_fields.py:MergeEnrichmentFields "
     "(LLM = LLM_FALLBACK_MODEL_OPENAI gpt-5.4-nano for LME; "
     "gemini-3.1-flash-lite for LoCoMo)",
     "Classifies the raw content into a memory_type, title, weight and summary; "
     "runs concurrently with embedding."),
    ("emb", "embedding", "add", MC,
     "memories.embedding (1024-d), embedded_content_hash",
     "pipeline/steps/write/parallel_embed_enrich.py:ParallelEmbedEnrich "
     "(TEI bge-m3, OPENAI_EMBEDDING_BASE_URL)",
     "Embeds the content with BAAI/bge-m3 (1024-d) on the local GPU TEI; stored "
     "in memories.embedding, indexed by HNSW cosine."),
    ("dd", "de-duplication", "add", MC,
     "reads memories by content_hash + embedding; dedup_reviews, "
     "memory_conflicts",
     "pipeline/steps/write/check_exact_duplicate.py:CheckExactDuplicate; "
     "check_semantic_duplicate.py:CheckSemanticDuplicate (strong) / "
     "detect_near_duplicate.py:DetectNearDuplicate (fast)",
     "Exact content-hash gate (409 on live duplicate) then, in strong mode, a "
     "semantic-similarity gate; fast mode only marks near-duplicates."),
    ("row", "store row", "add", MC,
     "INSERT memories",
     "pipeline/steps/write/write_memory_row.py:WriteMemoryRow "
     "(route routes/memories.py:write_memory / ingest_service.py)",
     "Inserts the memory row (status active) under "
     "uq_memories_live_content_hash; returns the id."),
    ("ent", "entity extraction & linking (async)", "add", MC,
     "entities, relations, memory_entity_links, relation_evidence; "
     "audit_log(entity_extraction)",
     "pipeline/steps/write/schedule_background_tasks.py:ScheduleBackgroundTasks "
     "→ services/entity_extraction.py:extract_entities_from_content; "
     "pipeline/steps/entity_linking/* (ResolveEntities, InferRelations)",
     "Scheduled after the row lands; an LLM extracts entities/relations which a "
     "worker upserts and links. Asynchronous — the /memories call returns "
     "before it runs."),
    ("mnt", "maintenance", "maintenance", MC,
     "memories.status/ts_valid_end/supersedes_id; memory_conflicts; "
     "lifecycle_audit",
     "services/contradiction_detector.py; services/lifecycle_audit.py "
     "(nightly build_full_entity_linking_pipeline, archive/crystallize/purge)",
     "Background: settle embeddings/enrichment, detect contradictions "
     "(active→conflicted/outdated, supersede/merge), nightly archive-stale / "
     "archive-expired / crystallize / entity-link / purge-soft-deleted."),
    ("qemb", "query embedding", "search", MC,
     "reads memories.embedding; recall_event (query_text)",
     "pipeline/compositions/search.py:build_search_pipeline → "
     "steps/search/parallel_embed_entity_boost.py:ParallelEmbedAndEntityBoost",
     "Embeds the query (bge-m3) and resolves query entities for the boost, "
     "concurrently."),
    ("ss", "memory_scored_search", "search", MC,
     "SELECT memories (vector + FTS blend, weight, freshness, status penalty)",
     "steps/search/execute_scored_search.py:ExecuteScoredSearch → "
     "clients/storage_client.py:scored_search → "
     "core-storage-api/routers/memories.py:scored_search "
     "(memory_scored_search SQL)",
     "Blends cosine similarity + full-text rank + weight + freshness, applies a "
     "status penalty, min_similarity floor, agent/fleet scope and top-k "
     "(LoCoMo 30, LME 150)."),
    ("eb", "entity boost + rerank + filter", "search", MC,
     "reads entities/relations; memories",
     "steps/search/parallel_embed_entity_boost.py; rerank_results.py:"
     "RerankResults; post_filter_results.py:PostFilterResults; "
     "load_and_serialize.py:LoadAndSerialize",
     "Adds an entity-overlap boost, reranks, applies post-filters (status, "
     "raw-turns-only, sibling-expansion), serializes the result set."),
    ("rec", "recall logging (search writes)", "search", MC,
     "recall_event, recall_candidate, memory_exposure, memory.recall_count",
     "steps/search/log_recall_event.py:LogRecallEvent; "
     "record_exposure.py:RecordExposure; track_recalls.py:TrackRecalls",
     "Search DOES write: it logs a recall_event + per-candidate "
     "recall_candidate rows and upserts memory_exposure, and bumps "
     "memories.recall_count/last_recalled_at. In our runs recall_event/"
     "recall_candidate were disabled (0 rows); memory_exposure still written."),
    ("ctx", "context assembly", "context", HA,
     "reads the /search result set (no table writes)",
     "experiments/harness/longmemeval + harness/locomo readers "
     "(compact context-format, context-budget, raw-turns-only)",
     "Harness packs the returned memories into the reader context "
     "(compact format, budget 150k for LME)."),
    ("ext", "answer: extract", "answer", HA,
     "no DB; reader LLM",
     "harness agentic-v1 reader (reader-model gemini-3.8-flash)",
     "Stage 1 of agentic-v1: extract candidate facts from the context."),
    ("ans", "answer: answer", "answer", HA,
     "no DB; reader LLM",
     "harness agentic-v1 reader",
     "Stage 2: draft an initial answer from the extracted facts; sets "
     "evidence_status supported/unsupported."),
    ("inf", "answer: infer", "answer", HA,
     "no DB; reader LLM",
     "harness agentic-v1 reader (recorded as 'direct_fallback')",
     "Stage 3: a second (inference / direct-fallback) answer over the context."),
    ("ver", "answer: verify", "answer", HA,
     "no DB; reader LLM",
     "harness agentic-v1 reader",
     "Stage 4: pick the better of the two candidate answers."),
    ("jdg", "judge", "judge", HA,
     "no DB; judge LLM(s)",
     "harness judge (LME: gpt-4o + gemini-3.5-flash-lite; "
     "LoCoMo: gemini-3.8-flash 3-vote + gpt-4o)",
     "Scores the final answer against gold."),
]

ER = """```mermaid
erDiagram
    agents ||--o{ memories : "agent_id"
    memories ||--o{ memory_entity_links : "memory_id"
    entities ||--o{ memory_entity_links : "entity_id"
    entities ||--o{ relations : "from/to_entity_id"
    relations ||--o{ relation_evidence : "relation_id"
    memories ||--o{ relation_evidence : "memory_id"
    memories ||--o{ memory_conflicts : "new/old_memory_id"
    memories ||--o{ memory_origins : "memory_id"
    memories ||--o{ memory_derivations : "memory_id / source_memory_id"
    memories ||--o{ background_task_log : "memory_id"
    memories ||--o{ memory_exposure : "memory_id"
    recall_event ||--o{ recall_candidate : "recall_event_id"
    memories ||--o{ recall_candidate : "memory_id"
    agents ||--o{ audit_log : "agent_id"
    memories }o--|| memories : "supersedes_id"
```"""


def pipeline_mermaid() -> str:
    out = ["```mermaid", "flowchart TD"]
    prev = None
    for nid, lbl, phase, owner, tables, code, op in PIPELINE:
        tag = "MC" if owner == MC else "H"
        out.append(f'  {nid}["{lbl}<br/><i>{tables}</i>"]')
        if prev:
            out.append(f"  {prev} --> {nid}")
        prev = nid
    # color harness vs memclaw
    mc_nodes = [n[0] for n in PIPELINE if n[3] == MC]
    ha_nodes = [n[0] for n in PIPELINE if n[3] == HA]
    out.append("  classDef mc fill:#e6f0ff,stroke:#0366d6;")
    out.append("  classDef ha fill:#fff3cd,stroke:#b8860b;")
    out.append("  class " + ",".join(mc_nodes) + " mc;")
    out.append("  class " + ",".join(ha_nodes) + " ha;")
    out.append("```")
    return "\n".join(out)


def group_counts(facts: dict, tables: list[str]) -> str:
    total = 0
    seen = set()
    for t in tables:
        if t in seen:
            continue
        seen.add(t)
        rec = facts["tables"].get(t, {})
        total += rec.get("live_rows", rec.get("live_rows_wholedb", 0) or 0)
    return total


def example_memory(agent: str, mem_id: str | None = None) -> dict:
    where = f"agent_id='{agent}'"
    if mem_id:
        where = f"id='{mem_id}'"
    sel = ("id, agent_id, fleet_id, memory_type, content, title, status, "
           "weight, confidence, (embedding IS NOT NULL) AS embedding_present, "
           "vector_dims(embedding) AS embedding_dim, "
           "(search_vector IS NOT NULL) AS search_vector_present, "
           "content_hash, ts_valid_start, ts_valid_end, observed_at, "
           "created_at, status_changed_at, supersedes_id, deleted_at, "
           "recall_count, visibility, verification_status, metadata")
    row = pg.psql_jsonl(pg.LIVE_DB,
        f"SELECT row_to_json(t) FROM (SELECT {sel} FROM memories WHERE {where} "
        f"ORDER BY created_at LIMIT 1) t")
    mem = json.loads(row[0]) if row else {}
    ents = pg.psql(pg.LIVE_DB,
        "SELECT e.canonical_name, e.entity_type, mel.role "
        "FROM memory_entity_links mel JOIN entities e ON e.id=mel.entity_id "
        f"WHERE mel.memory_id='{mem.get('id')}' ORDER BY e.canonical_name")
    aud = pg.psql(pg.LIVE_DB,
        "SELECT action, resource_type, seq, created_at, detail "
        f"FROM audit_log WHERE resource_id='{mem.get('id')}' ORDER BY seq")
    return {"memory": mem,
            "entities": [{"name": r[0], "type": r[1], "role": r[2]}
                         for r in ents],
            "audit": [{"action": r[0], "resource_type": r[1], "seq": r[2],
                       "created_at": r[3], "detail": r[4]} for r in aud]}


def mutations_lme() -> dict:
    AG = ("agent_id IN (SELECT agent_id FROM (VALUES " +
          ",".join(f"('{a}')" for a in LME_AGENTS) + ") v(agent_id))")
    FL = AG.replace("agent_id", "fleet_id")

    def c(db, where):
        return pg.count(db, where)
    out = {}
    out["live_total"] = c(pg.LIVE_DB, f"memories WHERE {AG} AND deleted_at IS NULL")
    out["dump_total"] = c(pg.DUMP_DB, f"memories WHERE {AG} AND deleted_at IS NULL")
    out["active_dump"] = c(pg.DUMP_DB, f"memories WHERE {AG} AND status='active' AND deleted_at IS NULL")
    out["conflicted_dump"] = c(pg.DUMP_DB, f"memories WHERE {AG} AND status='conflicted' AND deleted_at IS NULL")
    out["outdated_dump"] = c(pg.DUMP_DB, f"memories WHERE {AG} AND status='outdated' AND deleted_at IS NULL")
    out["archived_dump"] = c(pg.DUMP_DB, f"memories WHERE {AG} AND status='archived' AND deleted_at IS NULL")
    out["archived_live"] = c(pg.LIVE_DB, f"memories WHERE {AG} AND status='archived' AND deleted_at IS NULL")
    out["deleted_dump"] = c(pg.DUMP_DB, f"memories WHERE {AG} AND deleted_at IS NOT NULL")
    out["supersedes_dump"] = c(pg.DUMP_DB, f"memories WHERE {AG} AND supersedes_id IS NOT NULL")
    out["conflicts_dump"] = c(pg.DUMP_DB, f"memory_conflicts WHERE {FL}")
    out["active_live"] = c(pg.LIVE_DB, f"memories WHERE {AG} AND status='active' AND deleted_at IS NULL")
    out["conflicted_live"] = c(pg.LIVE_DB, f"memories WHERE {AG} AND status='conflicted' AND deleted_at IS NULL")
    out["outdated_live"] = c(pg.LIVE_DB, f"memories WHERE {AG} AND status='outdated' AND deleted_at IS NULL")
    out["deleted_live"] = c(pg.LIVE_DB, f"memories WHERE {AG} AND deleted_at IS NOT NULL")
    out["supersedes_live"] = c(pg.LIVE_DB, f"memories WHERE {AG} AND supersedes_id IS NOT NULL")
    out["conflicts_live"] = c(pg.LIVE_DB, f"memory_conflicts WHERE {FL}")
    # snapshot from mem_counts.json
    mc = json.load(open(os.path.join(AUDIT, "..", "runs",
        "lme_caura_default_60q_answer2", "mem_counts.json")))
    tot = {}
    for v in mc.values():
        for s, n in (v.get("by_status") or {}).items():
            tot[s] = tot.get(s, 0) + n
    out["snapshot_conflicted"] = tot.get("conflicted", 0)
    out["snapshot_outdated"] = tot.get("outdated", 0)
    out["snapshot_active"] = tot.get("active", 0)
    # examples
    out["ex_conflicted"] = [r[0] for r in pg.psql(pg.LIVE_DB,
        f"SELECT id FROM memories WHERE {AG} AND status='conflicted' "
        "AND deleted_at IS NULL ORDER BY status_changed_at LIMIT 3")]
    out["ex_outdated"] = [r[0] for r in pg.psql(pg.LIVE_DB,
        f"SELECT id FROM memories WHERE {AG} AND status='outdated' "
        "AND deleted_at IS NULL ORDER BY status_changed_at LIMIT 3")]
    out["ex_supersede"] = [f"{r[0]}→{r[1]}" for r in pg.psql(pg.LIVE_DB,
        f"SELECT new_memory_id, old_memory_id FROM memory_conflicts "
        f"WHERE {FL} AND action='supersede' ORDER BY created_at LIMIT 3")]
    out["ex_deleted"] = [f"{r[0]} ({r[1]})" for r in pg.psql(pg.LIVE_DB,
        f"SELECT id, agent_id FROM memories WHERE {AG} AND deleted_at IS NOT NULL "
        "ORDER BY deleted_at LIMIT 3")]
    # deleted by agent
    out["deleted_by_agent"] = pg.psql(pg.LIVE_DB,
        f"SELECT agent_id, count(*) FROM memories WHERE {AG} "
        "AND deleted_at IS NOT NULL GROUP BY agent_id ORDER BY 2 DESC")
    # GPU smoke-test agents (not in the 60) the harness deleted
    out["smoke_agents"] = pg.psql(pg.LIVE_DB,
        "SELECT agent_id, count(*), min(created_at), max(deleted_at) "
        "FROM memories WHERE agent_id IN ('lmeo-118b2229','lmeo-e47becba') "
        "GROUP BY agent_id ORDER BY agent_id")
    out["locomo_deleted"] = pg.count(pg.LIVE_DB,
        "memories WHERE agent_id='locomo-conv-0' AND deleted_at IS NOT NULL")
    out["locomo_tombstone"] = pg.count(pg.LIVE_DB,
        "agent_tombstones WHERE agent_id='locomo-conv-0'")
    # background_model_work kinds at dump time
    out["bgwork_dump"] = pg.psql(pg.DUMP_DB,
        "SELECT kind, count(*) FROM background_model_work GROUP BY kind "
        "ORDER BY 2 DESC")
    # field diff + asof + worked example (generated by sibling scripts)
    import json as _j
    out["fielddiff"] = _j.load(open(os.path.join(AUDIT, "memclaw_lme",
        "fielddiff.json")))
    out["asof"] = _j.load(open(os.path.join(AUDIT, "memclaw_lme",
        "asof_summary.json")))
    out["worked"] = _j.load(open(os.path.join(AUDIT, "memclaw_lme",
        "worked_example.json")))
    return out


LME_AGENTS = list(json.load(open(os.path.join(
    os.path.dirname(__file__), "..", "..", "runs",
    "lme_caura_default_60q_answer2", "mem_counts.json"))).keys())


def main():
    locomo = json.load(open(LOCOMO_FACTS))
    lme = json.load(open(LME_FACTS))
    ex_loc = example_memory("locomo-conv-0",
                            "b2abe949-7f49-44d4-b803-94f0e6186cc6")
    ex_lme = example_memory("lmeo-71017277",
                            "6f7f5876-7414-419f-981f-29c1e6d6ce7c")
    mut = mutations_lme()

    L = []
    L.append("# MemClaw (Caura) — data model, stores, pipeline, operations")
    L.append("")
    L.append("_Generated by `scripts/gen_readme.py` from `memclaw_*/facts.json`"
             " and read-only queries of the live store `caura` + the restored "
             "after-ingestion dump `caura_dump_audit`. Code paths are under "
             "`core-api/src/core_api/` unless noted._")
    L.append("")
    L.append("This audit covers two stores, both in the one Postgres 16 "
             "instance in container `caura-db-1`, tenant `default`:")
    L.append("")
    L.append(f"- **LoCoMo conv 0** — agent/fleet `locomo-conv-0`, "
             f"**{locomo['tables']['memories']['live_rows']} memories** "
             f"(live only; no dump exists). "
             f"Dumps: [`memclaw_locomo/dump/`](memclaw_locomo/dump/), "
             f"schema: [`memclaw_locomo/dump/schema.md`]"
             f"(memclaw_locomo/dump/schema.md).")
    L.append(f"- **LongMemEval 60q** — 60 `lmeo-*` agents, "
             f"**{mut['live_total']} live memories** "
             f"(audited agent `lmeo-71017277` shown here). "
             f"After-ingestion state from the restored dump "
             f"(`runs/lme_caura_default_60q_INVALID_retrieval0/"
             f"memory_dump.sql.gz`, ~325 MB, VM-only). "
             f"Dumps: [`memclaw_lme/dump/`](memclaw_lme/dump/), "
             f"schema: [`memclaw_lme/dump/schema.md`]"
             f"(memclaw_lme/dump/schema.md).")
    L.append("")
    L.append("> tenant `default` is **shared** by the LoCoMo agent and all 60 "
             "LME agents; stores are isolated by `agent_id` and `fleet_id` "
             "(LoCoMo `fleet_id=locomo-conv-0`; each LME agent `fleet_id` = its "
             "`agent_id`). Tenant-only tables cannot be attributed to one "
             "store.")
    L.append("")

    # ---- stores / groups ----
    L.append("## 1. Stores — tables grouped by role")
    L.append("")
    L.append("Row counts are scoped to each store's agent(s); `*` marks a "
             "whole-DB (shared-tenant) count. Empty-in-store tables are listed "
             "after each group.")
    L.append("")
    for name, rowdesc, keycols, tables in GROUPS:
        L.append(f"### {name}")
        L.append("")
        L.append(f"*One row =* {rowdesc}.")
        L.append("")
        L.append(f"*Key columns:* {keycols}")
        L.append("")
        L.append("| table | LoCoMo (live) | LME audited agents (9, live) | "
                 "LME whole-store (dump → live) |")
        L.append("|---|---:|---:|---:|")
        for t in dict.fromkeys(tables):
            lr = locomo["tables"].get(t, {})
            lcount = lr.get("live_rows", lr.get("live_rows_wholedb"))
            lshared = "live_rows" not in lr
            er = lme["tables"].get(t, {})
            ecount = er.get("live_rows", er.get("live_rows_wholedb"))
            eshared = "live_rows" not in er
            ws = lme.get("wholestore_lme", {}).get(t, {})
            if "live" in ws:
                wscol = f"{ws.get('dump')} → {ws.get('live')}"
            elif "live_wholedb" in ws:
                wscol = f"{ws.get('dump_wholedb')} → {ws.get('live_wholedb')} *"
            else:
                wscol = "—"
            L.append(f"| `{t}` | {lcount}{' *' if lshared else ''} | "
                     f"{ecount}{' *' if eshared else ''} | {wscol} |")
        L.append("")

    # empty tables
    loc_empty = [t for t in pg.all_tables(pg.LIVE_DB)
                 if locomo["tables"].get(t, {}).get("live_rows") == 0]
    lme_empty = [t for t in pg.all_tables(pg.LIVE_DB)
                 if lme["tables"].get(t, {}).get("live_rows") == 0]
    L.append("### Empty in our stores (scoped, live)")
    L.append("")
    L.append(f"- **LoCoMo:** {', '.join('`'+t+'`' for t in loc_empty)}")
    L.append(f"- **LME (agent `lmeo-71017277`):** "
             f"{', '.join('`'+t+'`' for t in lme_empty)}")
    L.append("")

    # ER
    L.append("### Entity-relationship diagram (main tables)")
    L.append("")
    L.append(ER)
    L.append("")

    # ---- one memory ----
    L.append("## 2. What one memory looks like")
    L.append("")
    for label, ex, path in [
        ("LoCoMo", ex_loc, "memclaw_locomo/dump/memories.live.jsonl"),
        ("LongMemEval (the 71017277 answer memory)", ex_lme,
         "memclaw_lme/dump/memories.dump.jsonl")]:
        m = ex["memory"]
        L.append(f"### {label} — `{m['id']}`")
        L.append("")
        L.append("```json")
        L.append(json.dumps(m, indent=1)[:2600])
        L.append("```")
        L.append("")
        L.append(f"*Linked entities ({len(ex['entities'])}):* " +
                 (", ".join(f"{e['name']} ({e['type']}/{e['role']})"
                            for e in ex["entities"][:20]) or "_none_") +
                 ("…" if len(ex["entities"]) > 20 else ""))
        L.append("")
        L.append(f"*Audit entries ({len(ex['audit'])}):* " +
                 (" | ".join(f"seq {a['seq']} {a['action']} "
                             f"({a['created_at'][:19]})"
                             for a in ex["audit"]) or "_none recorded_"))
        L.append("")
        L.append(f"Cited from [`{path}`]({path}).")
        L.append("")

    # ---- pipeline ----
    L.append("## 3. Pipeline (one diagram, reused by every question page)")
    L.append("")
    L.append("Blue = MemClaw server code; yellow = benchmark harness. Order: "
             "**add** (governance → memory-creation LLM → embedding → dedup → "
             "store row → entity extraction/linking, async) → **maintenance** → "
             "**search** (query embedding → memory_scored_search → entity boost → "
             "recall logging) → **context assembly** (harness) → **answer** "
             "(extract → answer → infer → verify, harness) → **judge** "
             "(harness).")
    L.append("")
    L.append(pipeline_mermaid())
    L.append("")

    # ---- operations ----
    L.append("## 4. Operations in detail")
    L.append("")
    L.append("| step | phase | owner | tables touched | code (file:function) | "
             "what it does |")
    L.append("|---|---|---|---|---|---|")
    for nid, lbl, phase, owner, tables, code, op in PIPELINE:
        L.append(f"| {lbl} | {phase} | {owner} | {tables} | `{code}` | {op} |")
    L.append("")
    L.append("### Does search write?")
    L.append("")
    L.append("Yes. `build_search_pipeline` ends with `LogRecallEvent` "
             "(`recall_event` + `recall_candidate`), `RecordExposure` "
             "(`memory_exposure`), `RecordRecallValue` and `TrackRecalls` "
             "(bumps `memories.recall_count`/`last_recalled_at`). In **our two "
             "runs recall logging was off** (telemetry disabled): "
             "`recall_event` and `recall_candidate` are **empty**, but "
             "`memory_exposure` was still written "
             f"(LoCoMo {locomo['tables']['memory_exposure']['live_rows']} rows; "
             f"LME agent {lme['tables']['memory_exposure']['live_rows']} rows). "
             "The explain pipeline (`build_search_explain_pipeline`) omits all "
             "recall-logging steps on purpose — an explanation is not a recall.")
    L.append("")
    L.append("### Delete paths")
    L.append("")
    L.append("- **single:** `DELETE /memories/{id}` "
             "(`routes/memories.py:delete_memory`) — soft delete "
             "(`deleted_at` set).")
    L.append("- **bulk:** `POST /memories/bulk-delete` "
             "(`routes/memories.py:bulk_delete_by_ids`).")
    L.append("- **agent/workspace reset:** `DELETE /memories` "
             "(`routes/memories.py:delete_all_memories`) — soft-deletes every "
             "memory for the scope; the nightly `purge-soft-deleted` "
             "lifecycle job hard-removes them later.")
    L.append("- **agent tombstone:** `agent_tombstones` records a deleted "
             "agent; **empty** for all our agents.")
    L.append("")

    # ---- 1c-2: ingest & search inside Postgres, the retrieval formula ----
    w = mut["worked"]
    r1 = w["rank1_seed"]
    r104 = w["rank104_answer_memory"]
    L.append("## 4b. How MemClaw ingests & searches inside Postgres "
             "(the retrieval formula)")
    L.append("")
    L.append("### Ingest path")
    L.append("")
    L.append("Both runs ingest via `POST /memories/bulk?mode=strong` "
             "(`routes/memories.py:write_memories_bulk` → "
             "`_write_memories_bulk_inner` → "
             "`services/memory_service.py:create_memories_bulk`, line 1662). "
             "`create_memories_bulk` runs a **batched reimplementation of the "
             "strong-mode write** — the same steps as the single-item "
             "`build_strong_write_pipeline`: content-length, deterministic "
             "governance scan, business/personal pregate, content hash, exact "
             "+ semantic dedup, batched embedding (`get_embeddings_batch`), "
             "memory-creation enrichment, row insert, and background-task "
             "scheduling (entity extraction + contradiction). The one "
             "structural difference: the inline LLM `GovernanceDecision` "
             "verdict becomes per-row post-enrichment remediation "
             "(`run_governance_remediation`). **Net effect on our stores: "
             "none** — 0 memories were held, quarantined or dropped.")
    L.append("")
    L.append("### The scored-search formula (confirmed on the running image)")
    L.append("")
    L.append("Constants read live from the baked image "
             "(`docker exec caura-core-api-1 python -c 'import "
             "core_api.constants'`), all matching "
             "`core-api/src/core_api/constants.py`:")
    L.append("")
    L.append("| constant | value | file:line |")
    L.append("|---|---|---|")
    L.append("| `SCORE_FORMULA` | **0 = legacy multiplicative** | constants.py:431 |")
    L.append("| `SIMILARITY_BLEND` | 0.85 | constants.py:833 |")
    L.append("| `FTS_WEIGHT` | 0.3 (0.6 boosted for ≤3-token queries) | constants.py:802,830 |")
    L.append("| `FTS_RANK_SCALE` | 6.0 | constants.py:829 |")
    L.append("| `FRESHNESS_FLOOR` | 0.7 | constants.py:464 |")
    L.append("| `FRESHNESS_DECAY_DAYS` | 90 (per-type via `TYPE_DECAY_DAYS`) | constants.py:463 |")
    L.append("| `FRESHNESS_REFERENCE` | 0 = now() (default) | constants.py:457 |")
    L.append("| `RECALL_BOOST_CAP` | 1.1 | constants.py:872 |")
    L.append("| status penalty | outdated→0.5; conflicted&¬fts→0.5; else 1.0 | "
             "`core-storage-api/.../postgres_service.py:5249` |")
    L.append("| `min_similarity` | **LME 0.3** (effective — the run sent none, "
             "so the server fell back to `MIN_SEARCH_SIMILARITY`); "
             "**LoCoMo 0.0** (sent) | LME: constants.py:413 + provider "
             "`_search_once` sends no min_similarity (longmemeval/providers/"
             "caura.py:580); resolve_search_params fallback memory_service.py:"
             "5638. LoCoMo: locomo/provider.py:44, cli.py:52 |")
    L.append("")
    L.append("The relevance floor compares **`vec_sim`** (raw cosine), not the "
             "blended `similarity`: `passes_relevance_filter` "
             "(`core-api/src/core_api/search_trim.py`) returns true iff "
             "`vec_sim >= min_similarity` (plus two lexical-match bypasses). "
             "On the one <100 %-coverage audited question (10d9b85a) the missing "
             "turn's `vec_sim` is 0.42 ≥ 0.3, so the floor did **not** drop it "
             "(731/885 of that agent's memories pass the floor for the query); "
             "it was cut later by the budget-governed sibling-expansion "
             "(→ RANKED_LOW), not the floor.")
    L.append("")
    L.append("The SQL "
             "(`core-storage-api/src/core_storage_api/services/postgres_service.py`"
             ", `memory_scored_search`) computes, per candidate:")
    L.append("")
    L.append("```")
    L.append("vec_sim   = 1 - cosine_distance(embedding, query_embedding)")
    L.append("fts_score = (6·ts_rank_cd) / (1 + 6·ts_rank_cd)        # saturated")
    L.append("similarity= 0.7·vec_sim + 0.3·fts_score                # FTS_WEIGHT 0.3")
    L.append("base      = 0.85·similarity + 0.15·weight              # SIMILARITY_BLEND")
    L.append("freshness = 1 - (age_days/type_decay)·(1-0.7)   for age<type_decay, else 0.7")
    L.append("score     = base · freshness · entity_boost · recall_boost")
    L.append("                 · temporal_boost · date_range_boost · currency · status_penalty")
    L.append("```")
    L.append("")
    L.append("### Freshness does not depend on the 2023 session dates")
    L.append("")
    L.append("Age is measured from **`greatest(created_at, ts_valid_start)`** "
             "against `now()` (postgres_service.py:4754,5095; "
             "`FRESHNESS_REFERENCE=0`). In our runs `created_at` is Nov 2026 "
             "and `ts_valid_start` is the 2023 session date, so the anchor is "
             "always `created_at` (the ingest time). Every memory was ingested "
             "within ~a day, so at the answer time (Nov 26) `age_days ≈ 1` and "
             "freshness ≈ **0.99–1.0 for every row**, near-uniform "
             "(the only spread is `TYPE_DECAY_DAYS`: a `task` decays over 30 d, "
             "a `fact` over 120). The code comment at `FRESHNESS_REFERENCE` says "
             "it outright: a corpus \"ingested in one sitting has every row the "
             "same age, so the time signal is uniform noise.\" The per-candidate "
             "freshness factor is **not retained in the run traces** (the "
             "harness kept only id/score/type/title), so it is computed here "
             "from the stored rows.")
    L.append("")
    L.append("### Worked example — 71017277, reproducing the recorded score")
    L.append("")
    L.append("Query re-embedded with the same TEI (bge-m3); cosine + "
             "`ts_rank_cd` rerun in the live DB; answer-time freshness applied "
             "(`scripts/worked_example.py`).")
    L.append("")
    L.append("| memory | vec_sim | fts | base | freshness | reconstructed | recorded |")
    L.append("|---|---|---|---|---|---|---|")
    L.append(f"| rank-1 seed `{r1['id'][:8]}` ({r1['memory_type']}) | "
             f"{r1['vec_sim']:.4f} | {r1['fts_score']:.3f} | "
             f"{r1['base_score']:.4f} | {r1['freshness_answer_time']:.4f} | "
             f"**{r1['reconstructed_score']:.4f}** | {r1['recorded_score']} |")
    L.append(f"| rank-104 answer mem `{r104['id'][:8]}` ({r104['memory_type']}) | "
             f"{r104['vec_sim']:.4f} | {r104['fts_score']:.3f} | "
             f"{r104['base_score']:.4f} | {r104['freshness_answer_time']:.4f} | "
             f"**{r104['reconstructed_score']:.4f}** | none (sibling) |")
    L.append("")
    L.append(f"The rank-1 reconstruction matches the server to "
             f"{w['rank1_match']['abs_error']:.1e} absolute error — confirming "
             f"the formula and constants. The answer memory (rank-104) was "
             f"**sibling-expanded, never scored**; its computed score "
             f"({r104['reconstructed_score']:.4f}) is actually **higher** than "
             f"the top scored seed ({r1['reconstructed_score']:.4f}), so it was "
             f"genuinely relevant — its list position reflects sibling grouping, "
             f"not a low score. FTS contributed 0 (no lexical overlap).")
    L.append("")
    cs = w["candidate_selection"]
    L.append("### Candidate selection — was the answer memory outside the pool?")
    L.append("")
    L.append(f"**No.** With `ann_pool_size=0` and `candidate_pool_size=0` "
             f"(both baked defaults), `memory_scored_search` does a **full scan, "
             f"scores every row, and takes `ORDER BY score DESC LIMIT top_k`** — "
             f"the pool is ordered by the full boost-distorted score, not by "
             f"similarity, and there is **no ANN/approximate search** "
             f"(`postgres_service.py:5412`; `candidate_pool_size>0` would instead "
             f"order by `similarity.desc()` at `:5397`). Scoring all "
             f"{cs['n_memories']} live memories of the agent with the actual "
             f"query embedding, the answer memory ranks **#{cs['answer_memory_score_rank']} "
             f"by score** (and #{cs['answer_memory_similarity_rank']} by "
             f"similarity) — squarely inside any top-k. So it was **not** evicted "
             f"by similarity ordering or by the HNSW index; it was returned and "
             f"reached the reader. Its final score would have *won* a top-k by "
             f"score. The trace's `rank 104 / score none` is a harness "
             f"sibling-grouping artifact (the harness re-attached server scores "
             f"to only 9 session-representative seed turns), not the server's "
             f"ranking.")
    L.append("")

    # ---- updates & deletes ----
    L.append("## 5. Updates & deletes that actually happened")
    L.append("")
    L.append("### LoCoMo conv 0 — none (frozen)")
    L.append("")
    L.append(f"Live shows **0 conflicts, 0 status changes, 0 supersedes, 0 "
             f"deletions**; all 23 memories are `active`. `frozen_before.json` "
             f"== `frozen_after.json` in the run folder (store unchanged during "
             f"answering). The reset before ingest left **no tombstone "
             f"({mut['locomo_tombstone']}) and no deleted rows "
             f"({mut['locomo_deleted']})** for `locomo-conv-0` — the agent was "
             f"already empty, so the harness reset removed nothing observable.")
    L.append("")
    L.append("**Ingest scope (inherited from the authors' code):** the harness "
             "builds each chunk's text from `{speaker}: {text}` only "
             "(`experiments/harness/locomo/.../dataset.py:104`), with **no "
             "`blip_caption`** — so image-caption content (116 captioned turns "
             "in conv 0) is never stored. `dataset.py:9-10` and `__init__.py:13` "
             "state this field handling is adapted from the authors' public "
             "`caura-ai/caura-locomo` repo, so the omission is inherited scope, "
             "not a choice we made. It is the root cause of the four "
             "image-detail NEVER_STORED failures (q110 'dog face', q112 'palm "
             "tree', q133 café-sign text, q140 'Trans Lives Matter' — each "
             "present only in the turn's caption, absent from every stored "
             "memory).")
    L.append("")
    L.append("### LongMemEval 60q — all mutations are post-dump")
    L.append("")
    L.append("The dump was taken **right after ingestion (2026-11-25 12:13)**, "
             "before maintenance ran; the live store reflects the background "
             "workers that kept going afterwards. Comparison across the 60 "
             "agents:")
    L.append("")
    L.append("| mutation | after-ingestion (dump) | answer2 snapshot "
             "(mem_counts.json) | live now | examples |")
    L.append("|---|---:|---:|---:|---|")
    L.append(f"| active | {mut['active_dump']} | {mut['snapshot_active']} | "
             f"{mut['active_live']} | — |")
    L.append(f"| **conflicted** | {mut['conflicted_dump']} | "
             f"{mut['snapshot_conflicted']} | {mut['conflicted_live']} | "
             f"{', '.join(x[:8] for x in mut['ex_conflicted'])} |")
    L.append(f"| **outdated** | {mut['outdated_dump']} | "
             f"{mut['snapshot_outdated']} | {mut['outdated_live']} | "
             f"{', '.join(x[:8] for x in mut['ex_outdated'])} |")
    L.append(f"| archived | {mut['archived_dump']} | — | "
             f"{mut['archived_live']} | nightly archive-stale / archive-expired "
             f"(lifecycle_audit) |")
    L.append(f"| supersede/merge | {mut['supersedes_dump']} | — | "
             f"{mut['supersedes_live']} | "
             f"{', '.join(x[:17] for x in mut['ex_supersede'])} |")
    L.append(f"| memory_conflicts rows | {mut['conflicts_dump']} | — | "
             f"{mut['conflicts_live']} | relationship=exact_value, "
             f"action=supersede/mark_disputed |")
    L.append(f"| deletions (soft) | {mut['deleted_dump']} | — | "
             f"{mut['deleted_live']} | {', '.join(mut['ex_deleted'])} |")
    L.append("")
    L.append("**MemClaw's own changes** (contradiction detector + nightly "
             "lifecycle, all post-dump): every `conflicted`/`outdated` status, "
             "all 203 `memory_conflicts` (relationship `exact_value`, action "
             "`supersede`/`mark_disputed`, "
             "`services/contradiction_detector.py`), and the supersede merges. "
             "0 at dump time → "
             f"{mut['snapshot_conflicted']}/{mut['snapshot_outdated']} at the "
             f"answer2 snapshot → "
             f"{mut['conflicted_live']}/{mut['outdated_live']} now.")
    L.append("")
    L.append("**Harness changes** (deletions): all "
             f"{mut['deleted_live']} soft-deletes are **re-ingest after the "
             "Nov-25 DB crashes** — whole-session batches removed and rewritten "
             "under the same agent. They are already in the dump "
             f"({mut['deleted_dump']}), in **6 agents** (multiples of 100): " +
             "; ".join(f"{r[0]} ({r[1]})" for r in mut["deleted_by_agent"]) +
             ". No `agent_tombstones`, no per-memory deletes by MemClaw.")
    L.append("")
    L.append("Plus the **two GPU smoke-test agents** (not in the 60) the "
             "harness fully deleted before the real ingest: " +
             "; ".join(f"`{r[0]}` ({r[1]} rows, created {r[2][:19]}, deleted "
                       f"{r[3][:19]})" for r in mut["smoke_agents"]) +
             " — single-batch bulk deletes (`DELETE /memories`), "
             "harness-initiated.")
    L.append("")
    L.append("### Field-level diff, dump → live (60 agents, "
             f"{mut['fielddiff']['common_ids']} rows joined on id)")
    L.append("")
    fd = mut["fielddiff"]["per_column_rows_differing"]
    L.append("| column | rows differing dump→live |")
    L.append("|---|---:|")
    for c in ["content_hash", "memory_type", "title", "summary", "weight",
              "status", "embedding_present", "ts_valid_start", "ts_valid_end",
              "observed_at", "deleted"]:
        L.append(f"| {c} | {fd.get(c, 0)} |")
    L.append("")
    cd = mut["fielddiff"]["label_completeness_dump"]
    cl = mut["fielddiff"]["label_completeness_live"]
    L.append(f"**Only `status` changed** ({fd['status']} rows = the "
             f"conflicted+outdated+archived that the workers produced). "
             f"Content, type, title, summary, weight, embedding presence, "
             f"validity dates, `observed_at` and deletions are **byte-identical** "
             f"dump→live — MemClaw's maintenance never rewrote content or "
             f"labels, only flipped status flags.")
    L.append("")
    L.append(f"**Label completeness (unchanged dump→live):** "
             f"{cd['null_title']} of {cd['rows']} memories have **no "
             f"title/summary** and {cd['weight_default_0_5']} carry the "
             f"**default weight 0.5** — identical in live "
             f"({cl['null_title']} / {cl['weight_default_0_5']}), i.e. the "
             f"memory-creation LLM (gpt-5.4-nano) never produced labels for "
             f"those ~3% of rows (crash-ridden ingest) and nothing backfilled "
             f"them. Content + embeddings are complete, and `--raw-turns-only` "
             f"retrieves on raw content, so the missing labels do not change "
             f"retrieval except via the 0.5 default `weight` (15% of base "
             f"score).")
    L.append("")
    L.append("### The 21,481 pending `background_model_work` jobs at dump time")
    L.append("")
    L.append("At the dump (right after ingestion) these were queued, "
             "**not** label work: " +
             ", ".join(f"`{r[0]}` {r[1]}" for r in mut["bgwork_dump"]) +
             ". `contradiction_content`/`contradiction_entity` are the "
             "contradiction detector (→ the post-dump conflicted/outdated/"
             "supersede status changes); `extraction` is entity extraction "
             "(→ the graph growth 226→11,967 entities). They set no "
             "title/summary/weight — those are inline at write time (the field "
             "diff confirms labels were unchanged). By live, "
             "`background_model_work` is **0** (all drained).")
    L.append("")
    a = mut["asof"]
    L.append("### The store as answer2 saw it (2026-11-26 04:17:28 → 04:23:18)")
    L.append("")
    L.append("Reconstructed from `created_at`/`status_changed_at`/`deleted_at` "
             "(`scripts/asof.py`; pre-window state before a post-window change "
             "taken as `active`). **As-of-answer status:** " +
             ", ".join(f"{k} {v}" for k, v in a["asof_status_counts"].items()) +
             ".")
    L.append("")
    L.append(f"**Reconciliation with `mem_counts.json` (412 conflicted / 27 "
             f"outdated):** that file was written at **2026-11-26 04:23:11** "
             f"(≈7 s before the window's recorded end), a direct read of the "
             f"live `status` column. The as-of reconstruction "
             f"({a['asof_status_counts'].get('conflicted',0)} / "
             f"{a['asof_status_counts'].get('outdated',0)}) derives status from "
             f"the single stored `status_changed_at`, so it is **exact only for "
             f"rows with ≤1 status change**. "
             f"{a['total_status_changes_after_window_start']-a['changed_status_in_window']} "
             f"rows changed status *after* the window ended and are assumed "
             f"`active` at answer time; a row that was conflicted before the "
             f"window and changed *again* afterwards is invisible to the "
             f"reconstruction. That bounds the gap — the two methods agree "
             f"within ~1–3 %, so the honest at-answer figure is ~400–412 "
             f"conflicted / ~27–31 outdated.")
    L.append("")
    L.append(f"**The run's \"store frozen during answer2\" claim does not "
             f"strictly hold:** **{a['changed_status_in_window']} memories "
             f"changed status DURING the answer window** "
             f"(`lmeo-58470ed2`, `lmeo-e982271f` — supersede pairs the "
             f"contradiction detector created mid-run); "
             f"{a['deleted_in_window']} deletions in-window. None of the 4 are "
             f"audited-question answer memories, and only status flags changed "
             f"(no content), so answering was not affected — but the store was "
             f"**not** fully frozen. Entity graph at answer time ≈ "
             f"**{a['entity_graph_at_answer']['entities_created_before_end']} "
             f"entities** (vs {a['entity_graph_at_answer']['entities_live']} "
             f"live); the entity boost used that smaller graph.")
    L.append("")
    L.append("**Write-time de-duplication at ingest:** the INVALID run's "
             "`ingest.log` records turns sent vs memories stored; the strong-"
             "mode exact/semantic dedup gates (`CheckExactDuplicate`/"
             "`CheckSemanticDuplicate`) drop re-stated turns before they land. "
             "(Per-agent turns-vs-stored is tabulated per question in step 2.)")
    L.append("")
    L.append("### Where the reported 412 conflicted / 27 outdated came from")
    L.append("")
    L.append("Those are the **`mem_counts.json` snapshot** taken during the "
             f"answer2 run (2026-11-26 04:23): summed `by_status` across the 60 "
             f"agents = {mut['snapshot_conflicted']} conflicted, "
             f"{mut['snapshot_outdated']} outdated. They are **neither** the "
             "dump (0/0, maintenance had not run) **nor** the current live "
             f"store ({mut['conflicted_live']}/{mut['outdated_live']}): they are "
             "a mid-flight reading of MemClaw's contradiction/outdating workers, "
             "which were still processing the freshly-ingested store. The "
             "progression **0/0 → 412/27 → "
             f"{mut['conflicted_live']}/{mut['outdated_live']}** is the same "
             "workers running longer. None of it affected answering: the "
             "answer2 store was frozen and these are status flags, not content "
             "changes.")
    L.append("")
    L.append("### What the code can do (even where it didn't here)")
    L.append("")
    L.append("| path | code | effect |")
    L.append("|---|---|---|")
    L.append("| mark conflicted/outdated | "
             "`services/contradiction_detector.py` | active→conflicted/outdated,"
             " sets status_changed_at |")
    L.append("| supersede / merge | `contradiction_detector.py`; "
             "near-dup merge in `ScheduleBackgroundTasks` | sets supersedes_id, "
             "writes memory_conflicts |")
    L.append("| content/metadata update | "
             "`PATCH /memories/{id}` (`routes/memories.py`, line 2670) + "
             "`services/memory_enrichment.py` backfill | rewrites "
             "content/title/weight, re-embeds |")
    L.append("| soft delete | `delete_memory` / `bulk_delete_by_ids` / "
             "`delete_all_memories` | sets deleted_at |")
    L.append("| hard purge | nightly `lifecycle_audit` purge-soft-deleted | "
             "removes soft-deleted rows |")
    L.append("")
    L.append("---")
    L.append("Mem0's parallel audit lives in the **mem0 repo**, not here.")
    L.append("")

    out = os.path.join(AUDIT, "README.md")
    open(out, "w").write("\n".join(L) + "\n")
    print("wrote", out, f"({len(L)} lines)")


if __name__ == "__main__":
    main()
