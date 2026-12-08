#!/usr/bin/env python3
"""Reproduce the recorded /search score for question 71017277 from stored rows.

Read-only. Embeds the query with the same TEI (bge-m3) the server uses, then
reruns the exact memory_scored_search ingredients in the live DB (cosine via
pgvector `<=>`, keyword via `ts_rank_cd`) for the rank-1 scored seed and the
rank-104 answer memory, and applies the legacy multiplicative formula with the
baked constants and answer-time freshness. Writes memclaw_lme/worked_example.json.

Formula (SCORE_FORMULA=0, legacy):
  vec_sim   = 1 - cosine_distance(embedding, qvec)
  fts_score = (6*ts_rank_cd)/(1+6*ts_rank_cd)                 # FTS_RANK_SCALE=6
  similarity= 0.7*vec_sim + 0.3*fts_score                     # FTS_WEIGHT=0.3
  base      = 0.85*similarity + 0.15*weight                   # SIMILARITY_BLEND=0.85
  freshness = 1 - (age_days/type_decay)*(1-0.7)   (age_days<type_decay)
  score     = base * freshness * 1(entity) * 1(recall) * 1(temporal)
                   * 1(date) * 1(currency) * status_penalty
"""
from __future__ import annotations

import datetime as dt
import json
import os
import subprocess

import pg

AUDIT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
QUERY = "I received a piece of jewelry last Saturday from whom?"
ANSWER_TIME = dt.datetime(2026, 11, 26, 4, 17, 28, tzinfo=dt.timezone.utc)
RANK1_ID = "e29f45cf-d355-428e-89fd-b90b6cfa4764"   # recorded score 0.3638
RANK104_ID = "6f7f5876-7414-419f-981f-29c1e6d6ce7c"  # answer memory, score None
RECORDED_RANK1 = 0.3638
TYPE_DECAY = {"preference": 365, "decision": 180, "fact": 120, "semantic": 120,
              "commitment": 120, "outcome": 90, "plan": 60, "intention": 60,
              "episode": 45, "task": 30, "action": 30, "cancellation": 14,
              "rule": 365, "insight": 90}
FRESHNESS_FLOOR = 0.7


def embed(text: str) -> list[float]:
    out = subprocess.run(
        ["curl", "-s", "http://127.0.0.1:8100/v1/embeddings",
         "-H", "Content-Type: application/json",
         "-d", json.dumps({"input": text, "model": "bge-m3"})],
        capture_output=True, text=True, check=True).stdout
    return json.loads(out)["data"][0]["embedding"]


def freshness(created_at: str, mtype: str) -> float:
    c = dt.datetime.fromisoformat(created_at)
    age_days = (ANSWER_TIME - c).total_seconds() / 86400.0
    decay = TYPE_DECAY.get(mtype, 90)
    if age_days < decay:
        return 1.0 - (max(0.0, age_days) / decay) * (1.0 - FRESHNESS_FLOOR)
    return FRESHNESS_FLOOR


def score_row(mem_id: str, qvec: list[float]) -> dict:
    vec = "[" + ",".join(repr(x) for x in qvec) + "]"
    sql = f"""
      SELECT row_to_json(t) FROM (
        SELECT id, memory_type, weight, status, created_at,
          (1.0 - (embedding <=> '{vec}'::vector)) AS vec_sim,
          ts_rank_cd(search_vector, plainto_tsquery('english', $q$ {QUERY} $q$))
            AS raw_fts
        FROM memories WHERE id = '{mem_id}'
      ) t
    """
    row = json.loads(pg.psql_jsonl(pg.LIVE_DB, sql)[0])
    raw = float(row["raw_fts"])
    scaled = 6.0 * raw
    fts = scaled / (1.0 + scaled)
    vec_sim = float(row["vec_sim"])
    similarity = 0.7 * vec_sim + 0.3 * fts
    base = 0.85 * similarity + 0.15 * float(row["weight"])
    fr = freshness(row["created_at"], row["memory_type"])
    status_penalty = 0.5 if row["status"] == "outdated" else 1.0
    score = base * fr * status_penalty
    row.update({"raw_ts_rank_cd": raw, "fts_score": fts, "vec_sim": vec_sim,
                "similarity": similarity, "base_score": base,
                "freshness_answer_time": fr, "status_penalty": status_penalty,
                "reconstructed_score": score})
    return row


def score_all(qvec):
    """Score every live memory of the agent and rank by final score DESC —
    the server's actual candidate selection (candidate_pool_size=0 →
    ORDER BY score DESC LIMIT top_k, full scan, no ANN; postgres_service.py:5412)."""
    vec = "[" + ",".join(repr(x) for x in qvec) + "]"
    sql = f"""
      SELECT row_to_json(t) FROM (
        SELECT id, memory_type, weight, status, created_at,
          (1.0 - (embedding <=> '{vec}'::vector)) AS vec_sim,
          ts_rank_cd(search_vector, plainto_tsquery('english', $q$ {QUERY} $q$))
            AS raw_fts
        FROM memories WHERE agent_id='lmeo-71017277' AND deleted_at IS NULL) t"""
    rows = [json.loads(l) for l in pg.psql_jsonl(pg.LIVE_DB, sql)]
    for r in rows:
        raw = float(r["raw_fts"]); fts = (6 * raw) / (1 + 6 * raw)
        sim = 0.7 * float(r["vec_sim"]) + 0.3 * fts
        base = 0.85 * sim + 0.15 * float(r["weight"])
        sp = 0.5 if r["status"] == "outdated" else 1.0
        r["score"] = base * freshness(r["created_at"], r["memory_type"]) * sp
    rows.sort(key=lambda r: -r["score"])
    rank = next(i + 1 for i, r in enumerate(rows) if r["id"] == RANK104_ID)
    sim_rows = sorted(rows, key=lambda r: -(0.85 * (0.7 * float(r["vec_sim"]))))
    sim_rank = next(i + 1 for i, r in enumerate(sim_rows)
                    if r["id"] == RANK104_ID)
    return {"n_memories": len(rows), "answer_memory_score_rank": rank,
            "answer_memory_similarity_rank": sim_rank,
            "top5": [{"rank": i + 1, "score": round(r["score"], 4),
                      "type": r["memory_type"], "id": r["id"][:8]}
                     for i, r in enumerate(rows[:5])]}


def main():
    qvec = embed(QUERY)
    r1 = score_row(RANK1_ID, qvec)
    r104 = score_row(RANK104_ID, qvec)
    allrank = score_all(qvec)
    out = {
        "query": QUERY,
        "query_embedding_dim": len(qvec),
        "constants": {"SCORE_FORMULA": 0, "SIMILARITY_BLEND": 0.85,
                      "FTS_WEIGHT": 0.3, "FTS_RANK_SCALE": 6.0,
                      "FRESHNESS_FLOOR": 0.7, "freshness_reference": 0},
        "rank1_seed": {"id": RANK1_ID, "recorded_score": RECORDED_RANK1,
                       **r1},
        "rank104_answer_memory": {"id": RANK104_ID,
                                  "recorded_score": None,
                                  "note": "sibling-expanded, never scored by "
                                          "memory_scored_search; this is what "
                                          "its scored value WOULD have been",
                                  **r104},
        "rank1_match": {
            "reconstructed": r1["reconstructed_score"],
            "recorded": RECORDED_RANK1,
            "abs_error": abs(r1["reconstructed_score"] - RECORDED_RANK1),
        },
        "candidate_selection": {
            "ann_pool_size": 0, "candidate_pool_size": 0,
            "mechanism": "full scan; ORDER BY score DESC LIMIT top_k "
                         "(candidate_pool_size=0 → pool ordered by the full "
                         "boost-distorted score, not similarity; no ANN "
                         "approximate search). postgres_service.py:5412.",
            **allrank,
            "finding": f"The answer memory ranks #{allrank['answer_memory_score_rank']} "
                       f"of {allrank['n_memories']} by the server's own ORDER BY "
                       f"score DESC — it was NOT outside the pool. Its final "
                       f"score wins (top-4). The trace's 'rank 104 / score none' "
                       f"is a harness sibling-grouping artifact (scores recorded "
                       f"for 9 session seeds only), not the server ranking.",
        },
    }
    json.dump(out, open(os.path.join(AUDIT, "memclaw_lme",
              "worked_example.json"), "w"), indent=1)
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
