# locomo_caura_conv0 — Caura (MemClaw) on LoCoMo conversation 0 (conv-26)

Caura on **LoCoMo conversation 0** (conv-26), 152 scored questions in categories
1–4 (cat 5 excluded), following `harness/locomo/REPRODUCE.md`. Caura server 3.56.2;
agent `locomo-conv-0`.

**Reproduce (one line, from the repo root):**

```bash
bash experiments/scripts/run_locomo.sh --stage all
```

(`--check` does a free pre-check with a real tiny Vertex call per model to catch 404s.)

## Setup

Store configuration is **not published** for the authors' headline, so we build
our own store from conv0 with the published parameters. Every Gemini call (server
memory creation, reader, 3-vote judge) goes through **Vertex AI** (project
`project-6daf51c7-b33c-415b-954`, location `global` — gemini-3.x is not served
from `us-central1` for this project); entity extraction stays on AI Studio (the
server has no Vertex option for it); the gpt-4o second judge stays on OpenAI.
Auth is **Application Default Credentials** (org policy blocks service-account
keys).

| setting | value | source |
|---|---|---|
| pipeline | agentic-v1 | our choice |
| chunk_characters | 4000 | authors' published |
| top_k | 30 | authors' published |
| judge_votes | 3 (gemini-3.8-flash, seeds 7/13/42 recorded) | authors' published |
| thinking_tokens | 2048, applied to **reader only** (scope not published) | authors' published (value); our choice (scope) |
| min_similarity | 0.0 | authors' public code (`caura-locomo` provider; tenant default 0.3 discards LoCoMo paraphrases) |
| write_mode | strong | our choice |
| reader model | gemini-3.8-flash (Vertex) | authors' published |
| headline judge | gemini-3.8-flash, 3-vote (Vertex) | authors' published |
| second judge | gpt-4o single pass (OpenAI) | our choice (added, reported beside) |
| memory creation | gemini-3.1-flash-lite (Vertex) | our choice |
| entity extraction | gemini-3.1-flash-lite (AI Studio) | our choice (server has no Vertex option) |
| embedder | BAAI/bge-m3 local GPU TEI (1024-d) | our choice |
| reader / judge temperature | 0.0 / 0.0 | our choice (not published) |

## Results (categories 1–4)

| judge | overall | multi-hop | temporal | open-domain | single-hop |
|---|---|---|---|---|---|
| **gemini-3.8-flash 3-vote (headline)** | **90.8 % (138/152)** | 90.6 % | 94.6 % | 84.6 % | 90.0 % |
| gpt-4o (second judge) | 92.1 % (140/152) | 90.6 % | 97.3 % | 92.3 % | 90.0 % |

Judge agreement (3-vote vs gpt-4o): **144/152** (94.7 %).

**Authors (full set):** `EVIDENCE.md` → `locomo_caura_retrieval_accuracy_2026_09`
reports **77.9 % (1,199/1,540)** over all 1,540 scored cat 1–4 questions across all
10 conversations. The authors do **not** publish per-category figures for the
headline, so there is no per-category comparison. This is an independent rerun of
the authors' pipeline family, **not a reproduction**: their headline harness
(`caura-ai/yanki-locomo`) and per-question results are private, and this covers
conv 0 only (152 Q) vs their 1,540 — the numbers are **not directly comparable**.

### The conv0 caveat

The settled conv0 store holds **23 memories**, below `top_k = 30`, so `/search`
returns the **whole conversation** for every question — retrieval does no
selection here. Evidence coverage is therefore trivially **100 % per category**
(multi-hop 31/31, temporal 37/37, open-domain 11/11, single-hop 70/70), and the
number reflects the reader + judge on full context, not Caura's retrieval. This is
true for only **3 of the 10** conversations (the ones that settle to ≤ 30
memories); conv0 is one of them.

## Latency (ms)

| phase | p50 | p95 |
|---|---|---|
| search | 67 | 1161 |
| answer (agentic-v1) | 8879 | 35212 |
| total (search + answer + judge) | 17679 | 56037 |

## Tokens & cost per phase

Gemini rates are the placeholder values in `prices.json` (Vertex ≈ AI Studio
per-token); ingest tokens are **derived** (`ingest_trace.json`, server doesn't
expose per-memory usage); reader/judge tokens are **measured** from provider
usage. **Thinking tokens are reported separately** (reader only). `cost.md` in the
results folder is the authoritative cost view; authoritative $ should come from the
Google Cloud / OpenAI billing pages.

| phase | model | provider | in | out | thinking | $ |
|---|---|---|---|---|---|---|
| memory building (derived) | gemini-3.1-flash-lite | Vertex | 25,040 | 3,450 | — | 0.0114 |
| entity extraction (derived) | gemini-3.1-flash-lite | AI Studio | 25,040 | 3,450 | — | 0.0114 |
| retrieval context | — | — | 2,505,643 | — | — | incl. in reader input |
| reader | gemini-3.8-flash | Vertex | 2,906,906 | 45,207 | 10,703 | 0.8106 |
| judge — headline 3-vote | gemini-3.8-flash | Vertex | 206,514 | 15,441 | — | 0.0748 |
| judge — second | gpt-4o | OpenAI | 67,062 | 1,070 | — | 0.1784 |
| **total** | | | | | | **≈ 1.09** |

## Settled store (23 memories)

```json
{"total": 23, "by_type": {"episode": 6, "plan": 1, "preference": 4,
 "fact": 6, "task": 4, "decision": 2}, "settled": true,
 "stranded": {"embedding": 0}}
```

Frozen-store check during answering: **unchanged**.

## Per-question groups

Full per-question records — gold, our prediction, all 3 gemini votes + majority,
the gpt-4o verdict, failure label, evidence coverage, trace link — are in
[`question_groups/`](question_groups/):

- [`correct.json`](question_groups/correct.json) — 138 correct under the headline 3-vote judge.
- [`failed.json`](question_groups/failed.json) — 14 wrong under the headline 3-vote judge (table below).
- [`judge_disagreement.json`](question_groups/judge_disagreement.json) — 8 questions where the 3-vote and gpt-4o verdicts differ (table below).

The authors' **per-question** LoCoMo results are not published, so there is **no
per-question comparison** with the authors here.

### Failed under headline 3-vote judge (14)

| question | category | gold | our answer | failure label |
|---|---|---|---|---|
| [conv0_q005_cat2](traces/conv0_q005_cat2.json) | temporal | "The sunday before 25 May 2023" | "Melanie ran the charity race on the Sat…" | retrieved_wrong_answer |
| [conv0_q018_cat1](traces/conv0_q018_cat1.json) | multi-hop | "beach, mountains, forest" | "Melanie has camped in the mountains, in…" | judge_disagreement |
| [conv0_q028_cat2](traces/conv0_q028_cat2.json) | temporal | "The friday before 15 July 2023" | "Caroline attended the adoption meeting …" | judge_disagreement |
| [conv0_q059_cat3](traces/conv0_q059_cat3.json) | open-domain | "Somewhat, but not extremely r…" | "The chats do not explicitly state whether…" | retrieved_wrong_answer |
| [conv0_q066_cat1](traces/conv0_q066_cat1.json) | multi-hop | "Roast marshmallows, tell stor…" | "When hiking with her family, Melanie hi…" | retrieved_wrong_answer |
| [conv0_q076_cat1](traces/conv0_q076_cat1.json) | multi-hop | "19 October 2023" | "Based on the provided facts, the chat h…" | judge_disagreement |
| [conv0_q077_cat3](traces/conv0_q077_cat3.json) | open-domain | "Likely no; since this one wen…" | "Based on the chat history, Melanie does…" | judge_disagreement |
| [conv0_q085_cat4](traces/conv0_q085_cat4.json) | single-hop | "researching adoption agencies" | "Caroline's primary stated plan for the …" | judge_disagreement |
| [conv0_q112_cat4](traces/conv0_q112_cat4.json) | single-hop | "a sunset with a palm tree" | "Melanie and her kids painted flowers th…" | retrieved_wrong_answer |
| [conv0_q133_cat4](traces/conv0_q133_cat4.json) | single-hop | "A sign stating that someone i…" | "Based on the chat history, it is not sp…" | retrieved_wrong_answer |
| [conv0_q138_cat4](traces/conv0_q138_cat4.json) | single-hop | "An abstract painting with blu…" | "Caroline did not share a painting with …" | retrieved_wrong_answer |
| [conv0_q140_cat4](traces/conv0_q140_cat4.json) | single-hop | "\"Trans Lives Matter\"" | "Based on the chat history, the exact te…" | retrieved_wrong_answer |
| [conv0_q144_cat4](traces/conv0_q144_cat4.json) | single-hop | "He was scared but reassured b…" | "Based on the conversational evidence, t…" | retrieved_wrong_answer |
| [conv0_q151_cat4](traces/conv0_q151_cat4.json) | single-hop | "Went on a nature walk or hike" | "After the road trip, Melanie went on a …" | retrieved_wrong_answer |

### Judge disagreement — 3-vote vs gpt-4o (8)

| question | category | gemini 3-vote (majority) | gpt-4o | failure label |
|---|---|---|---|---|
| [conv0_q018_cat1](traces/conv0_q018_cat1.json) | multi-hop | WRONG (1/3) | CORRECT | judge_disagreement |
| [conv0_q028_cat2](traces/conv0_q028_cat2.json) | temporal | WRONG (0/3) | CORRECT | judge_disagreement |
| [conv0_q034_cat1](traces/conv0_q034_cat1.json) | multi-hop | CORRECT (2/3) | WRONG | — |
| [conv0_q056_cat1](traces/conv0_q056_cat1.json) | multi-hop | CORRECT (3/3) | WRONG | — |
| [conv0_q076_cat1](traces/conv0_q076_cat1.json) | multi-hop | WRONG (1/3) | CORRECT | judge_disagreement |
| [conv0_q077_cat3](traces/conv0_q077_cat3.json) | open-domain | WRONG (0/3) | CORRECT | judge_disagreement |
| [conv0_q085_cat4](traces/conv0_q085_cat4.json) | single-hop | WRONG (1/3) | CORRECT | judge_disagreement |
| [conv0_q110_cat4](traces/conv0_q110_cat4.json) | single-hop | CORRECT (3/3) | WRONG | — |
