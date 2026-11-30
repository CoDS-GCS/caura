# lme_caura_default_60q_answer2 — LongMemEval (60-question subset)

Caura (MemClaw) on the 60-question LongMemEval_S subset (10 per type — the same
questions Mem0 was evaluated on). This is the **valid** run: an **answer-only
rerun** (`--reuse-store`) on the frozen store ingested by
[`../lme_caura_default_60q_INVALID_retrieval0/`](../lme_caura_default_60q_INVALID_retrieval0/),
whose own answers were invalidated by DB crashes + silent empty retrievals.

**Reproduce (one line, from the repo root):**

```bash
bash experiments/scripts/run_lme.sh --run lme_caura_default_60q_answer2 --reuse-store lme_caura_default_60q_INVALID_retrieval0
```

## Setup

Goal: reproduce the authors' published headline `caura-500-opaque-compact`
(source: `harness/longmemeval/REPRODUCE.md`) on the 60 Q. Turn granularity,
opaque labels, `agentic-v1`, raw-turns-only. Caura server 3.56.2.

| role | model / setting | provider | source | matches authors? |
|---|---|---|---|---|
| reader (answering) | gemini-3.8-flash | Gemini (AI Studio) | harness `--reader-model` | ✅ |
| primary judge (headline) | gpt-4o (`gpt-4o-2024-08-06`) | OpenAI | harness `--judge-model` | ✅ |
| secondary judge | gemini-3.5-flash-lite | Gemini (AI Studio) | harness `--secondary-judge-model` | ✅ |
| entity extraction | gemini-3.1-flash-lite | Gemini (AI Studio) | `.env` `ENTITY_EXTRACTION_*` | ✅ (same model) |
| embeddings | BAAI/bge-m3 (1024-d) | local TEI (GPU) | `OPENAI_EMBEDDING_BASE_URL` → `http://tei-gpu:80/v1` | ✅ (same vectors) |
| **memory creation** (title/type/weight/summary) | **gpt-5.4-nano** | **OpenAI** | **unpinned `LLM_FALLBACK_MODEL_OPENAI`** | ❌ **deviation** |
| retrieval flags | `--sibling-expansion --sibling-window 0 --context-budget 150000 --raw-turns-only --no-as-of-recall --context-format compact`, top_k 150 | — | REPRODUCE.md published flags | ✅ |

**Deviations from the published headline:**

1. **Memory creation ran on `gpt-5.4-nano`** (OpenAI) because `PLATFORM_LLM_*`
   was left unset, so the write-path classifier fell back to its OpenAI default;
   the authors route it through Vertex Gemini. It only sets per-memory metadata
   (title/type/weight/summary) — raw-turn content and content-embeddings are
   identical, and `--raw-turns-only` drops derived memories either way, so
   retrieval is unaffected.
2. **Embedder served on a GPU MIG slice shared** with Mem0's qwen-TEI (authors:
   dedicated GPU TEI). Same model, identical vectors; only the serving host
   differs.
3. **Enrichment via the Gemini API key** (gemini-3.1-flash-lite) rather than the
   published Vertex endpoint; same model.
4. **60-question subset**, not the full 500. The authors' 60-subset numbers are a
   restriction of their published 500 run, not a fresh 60-only run.
5. **Harness reliability patch** — our `/search` retries (8 attempts, 30 s backoff
   cap) and *raises* `CauraRecallError` instead of the upstream silent `[]`; the
   200-path is unchanged, so healthy-run accuracy is identical. This is what makes
   answer2 valid where run 1 was not.

The store (52,921 memories) was **frozen** during answer2; the entity graph was
still back-filling (a slight disadvantage to us, never an inflation).

## Results

Headline judge is **gpt-4o**. **Overall: 53/60** (gpt-4o), 52/60 (gemini-3.5-flash-lite secondary).

| type | ours (gpt-4o) | ours (flash-lite) | authors (gpt-4o) |
|---|---|---|---|
| knowledge-update | 10/10 | 10/10 | 9/10 |
| multi-session | 7/10 | 7/10 | 8/10 |
| single-session-assistant | 10/10 | 9/10 | 9/10 |
| single-session-preference | 7/10 | 7/10 | 6/10 |
| single-session-user | 10/10 | 10/10 | 10/10 |
| temporal-reasoning | 9/10 | 9/10 | 9/10 |
| **overall** | **53/60** | **52/60** | **51/60** |

Authors = `caura-500-opaque-compact` restricted to our 60 ids (same gpt-4o judge,
`gpt-4o-2024-08-06`). We score **53/60 vs their 51/60 on the identical 60**.

### Evidence coverage (fully covered, per type)

| type | covered |
|---|---|
| knowledge-update | 9/9 |
| multi-session | 9/10 |
| single-session-assistant | 10/10 |
| single-session-preference | 10/10 |
| single-session-user | 8/8 |
| temporal-reasoning | 10/10 |

## Latency (p50 / p95, harness per-call, pause time excluded)

| phase | p50 | p95 |
|---|---|---|
| retrieval | 3.1 s | 12.0 s |
| answering | 15.9 s | 35.5 s |

vs authors' published medians: retrieval 7.6 s, answering 9.9 s. Median full-haystack
context ≈ 122,382 tokens (chars/4 est.); median reader total tokens ≈ 26,578.

## Tokens & cost (from provider billing)

Dollars are from the provider billing pages (Google AI Studio per-model spend;
OpenAI Usage per-model); per-run splits use the harness's exact recorded
reader-token shares; judge $ is estimated (the harness does not record judge
tokens). Mem0 never used the Gemini key, so Gemini spend is all-Caura.

| phase | model | role | $ |
|---|---|---|---|
| ingest (one-time) | gpt-5.4-nano (OpenAI) | memory creation | 29.76 |
| ingest (one-time) | gemini-3.1-flash-lite | entity extraction / graph | 33.33 |
| ingest (one-time) | bge-m3 (local GPU) | embeddings | 0.00 |
| **ingest subtotal** | | | **≈ 63.1** |
| answer2 | gemini-3.8-flash | reader | ~2.1 |
| answer2 | gpt-4o | primary judge | ~0.07 |
| answer2 | gemini-3.5-flash-lite | secondary judge | ~0.01 |
| **answer2 subtotal** | | | **≈ 2.2** |
| **full pipeline** | | | **≈ 65.3** |

- answer2 **reused** the store ingested by the INVALID run (`--reuse-store`), so
  answer2's **own** spend is only ~$2.2; the ~$63 ingest is one-time.
- The auto-generated token table the harness emits uses placeholder per-token
  rates and an estimate ~2.4× too high, and omits gpt-5.4-nano — it is superseded
  by the billing figures above.
- A separate ~$6.70 of gpt-5.4-nano on Nov 26 00:00–05:53 UTC was **background
  re-processing** of memory-creation tasks the Nov-25 DB crashes left pending
  (0 gpt-5.4-nano calls inside the 04:17–04:23 answer2 window) — caused by the
  crashes, not the experiment design.

## Per-question groups

Grouped by the headline (gpt-4o) verdict, ours vs the authors'. Full per-question
records — gold, both predictions, both our verdicts, their verdict, failure label,
trace link — are in [`question_groups/`](question_groups/).

**Both right (50):** [`question_groups/both_right.json`](question_groups/both_right.json).

### Ours right, theirs wrong (3) — [`json`](question_groups/ours_right_theirs_wrong.json)

| question | type | our answer | authors' answer | failure label |
|---|---|---|---|---|
| [618f13b2](traces/618f13b2.json) | knowledge-update | "You most recently stated on May 30, 2023 …" | "…there is a discrepancy…" | — |
| [778164c6](traces/778164c6.json) | single-session-assistant | "No Jamaican dish featuring snapper and fruit…" | "No Jamaican snapper dish containing fruit was…" | — |
| [caf03d32](traces/caf03d32.json) | single-session-preference | "Here are several practical tips and best prac…" | "Here are practical tips to help you get bett…" | — |

### Theirs right, ours wrong (1) — [`json`](question_groups/theirs_right_ours_wrong.json)

| question | type | our answer | authors' answer | failure label |
|---|---|---|---|---|
| [7405e8b1](traces/7405e8b1.json) | multi-session | "While you mentioned receiving a 40% discount…" | "It cannot be determined whether you received…" | retrieved_wrong_answer |

### Both wrong (6) — [`json`](question_groups/both_wrong.json)

| question | type | our answer | authors' answer | failure label |
|---|---|---|---|---|
| [09d032c9](traces/09d032c9.json) | single-session-preference | "Here are some practical tips to help extend …" | "Here are some effective tips to help improve…" | retrieved_wrong_answer |
| [0a995998](traces/0a995998.json) | multi-session | "Based on the details provided, here are the …" | "…there is **1 item**…" | retrieved_wrong_answer |
| [10d9b85a](traces/10d9b85a.json) | multi-session | "You mentioned attending a lecture on sustain…" | "…you spent 1 day a…" | not_stored |
| [1c0ddc50](traces/1c0ddc50.json) | single-session-preference | "Based on your ~40-minute commute…" | "Based on your ~40-minute commute…" | retrieved_wrong_answer |
| [35a27287](traces/35a27287.json) | single-session-preference | "Because your specific city or geographic loc…" | "Candidate 1: To give you specific event reco…" | judge_disagreement |
| [71017277](traces/71017277.json) | temporal-reasoning | "The chat history does not mention you receiv…" | "Based on your chat history from last Saturda…" | retrieved_wrong_answer |

Failure labels describe **our** pipeline (they are blank where our answer is
correct). Per-question `trace/<id>.json` has the full retrieved context, reader
trace, and both judges' reasons.
