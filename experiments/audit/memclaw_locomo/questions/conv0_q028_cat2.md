# conv0_q028_cat2 — temporal (locomo)

_Generated from `conv0_q028_cat2.json` by `scripts/gen_question.py`._

## Summary

| judge(s) failed | answer-mem rank | coverage | in context? | label | failed_operation |
|---|---|---|---|---|---|
| gemini-3.8-flash 3-vote (headline) | returned (1 of 23; whole conversation in context) | 100% | yes | **ANSWERED_WRONG** | answer (harness agentic-v1) — reader date arithmetic error |

## Pipeline for this question

Marks: ✓ worked · ✗ failed · – not reached. Failed step(s) red. The maintenance node carries the answer-memory status **as of the answer window**.

```mermaid
flowchart TD
  gov["add: governance ✓"]
  mc["add: memory-creation LLM ✓"]
  gov --> mc
  emb["add: embedding ✓"]
  mc --> emb
  dd["add: de-duplication ✓"]
  emb --> dd
  row["add: store row ✓<br/><i>memory id(s)</i>"]
  dd --> row
  ent["add: entity linking (async) ✓"]
  row --> ent
  mnt["maintenance ✓<br/><i>store frozen; all 23 memories active as-of answer (see READM</i>"]
  ent --> mnt
  qemb["search: query embedding ✓"]
  mnt --> qemb
  ss["search: memory_scored_search ✓<br/><i>memories</i>"]
  qemb --> ss
  eb["search: entity boost ✓"]
  ss --> eb
  ctx["context assembly (harness) ✓<br/><i>reader context</i>"]
  eb --> ctx
  ext["answer: extract (harness) ✓"]
  ctx --> ext
  ans["answer: answer (harness) ✗"]
  ext --> ans
  inf["answer: infer (harness) ✗"]
  ans --> inf
  ver["answer: verify (harness) ✓"]
  inf --> ver
  jdg["judge (harness) ✓"]
  ver --> jdg
  classDef fail fill:#ffd6d6,stroke:#c00,stroke-width:2px;
  class ans,inf fail;
```

## This part didn't work

- **answer: answer (harness) ✗** — answer (harness agentic-v1) — reader date arithmetic error
- **answer: infer (harness) ✗** — second answer repeated the miss

Working steps (evidence): add ✓ (memory stored), search ✓ (returned), context ✓ (in reader context) — except where marked ✗ above.

## Question

- **Asked:** When did Caroline go to the adoption meeting?
- **Gold:** The friday before 15 July 2023
- **Our answer:** Caroline attended the adoption meeting on Friday, 7 July 2023 (referred to as "last Friday" relative to Saturday, 15 July 2023).

**Judge verdicts**

- `gemini-3.8-flash 3-vote (headline)`: WRONG (votes ['WRONG', 'WRONG', 'WRONG'], seeds [7, 13, 42])
    - vote 1: {
  "reasoning": "
    - vote 2: {
  "explanation": "The
    - vote 3: {
  "
- `gpt-4o (second)`: CORRECT — {"label": "CORRECT"}

## Source turns that hold the answer

_All 23 memories (<= top_k 30) are returned for every question, so evidence coverage is 100% by construction._

- **D8:9** (Caroline, session_8 — 1:51 pm on 15 July, 2023):
  > text: That photo is stunning! So glad you bonded over our love of nature. Last Friday I went to a council meeting for adoption. It was inspiring and emotional - so many people wanted to create loving homes for children in need. It made me even more determined to adopt.

## Memories built from those turns

| id | type | ts_valid_start | status (as-of answer) | contains gold? | rank / in context | dump line |
|---|---|---|---|---|---|---|
| `c9a04ce0…` | preference | 2023-07-15T13:51:00+00:00 | active (frozen) | yes | returned, in ctx yes | `../dump/memories.live.jsonl`:9 |

## What the reader was given (agentic-v1 stages)

- **extract** → ["On Saturday, 15 July 2023 (Session 8), Caroline stated: 'Last Friday I went to a council meeting for adoption.'", 'The Friday immediately preceding Saturday, 15 July 2023 was 7 July 2023.']
- **answer** (initial) → Caroline attended the adoption meeting on Friday, 7 July 2023 (referred to as "last Friday" relative to Saturday, 15 July 2023).
- **infer** → Caroline attended the adoption meeting on Friday, 7 July 2023 (referred to as "last Friday" on 15 July 2023).
- **verify** → Candidate 1 directly and accurately states the inferred date (Friday, 7 July 2023) along with the conversational context.
- evidence_status=`inferable`, support_status=`inferable`

## Why (2 sentences)

Session 8 is dated Saturday 2023-07-15 and the source says 'Last Friday I went to a council meeting for adoption', so the Friday before is 2023-07-14; the reader's own fact miscomputed it as 2023-07-07 and answered July 7. A reader date-arithmetic error (headline 3-vote rejected; gpt-4o lenient).

## My observation

_(empty)_

## Links

- trace: [`../../../runs/locomo_caura_conv0/traces/conv0_q028_cat2.json`](../../../runs/locomo_caura_conv0/traces/conv0_q028_cat2.json)
- ingest_trace: [`../../../runs/locomo_caura_conv0/ingest_trace.json`](../../../runs/locomo_caura_conv0/ingest_trace.json)
- failures_md: [`../../../results/locomo_caura_conv0/failures.md`](../../../results/locomo_caura_conv0/failures.md)
- question_groups: [`../../../runs/locomo_caura_conv0/question_groups`](../../../runs/locomo_caura_conv0/question_groups)
- results: [`../../../results/locomo_caura_conv0/per_question.json`](../../../results/locomo_caura_conv0/per_question.json)
- this record: [`conv0_q028_cat2.json`](conv0_q028_cat2.json)
