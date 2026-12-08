# conv0_q005_cat2 — temporal (locomo)

_Generated from `conv0_q005_cat2.json` by `scripts/gen_question.py`._

## Summary

| judge(s) failed | answer-mem rank | coverage | in context? | label | failed_operation |
|---|---|---|---|---|---|
| gemini-3.8-flash 3-vote (headline), gpt-4o (second) | returned (1 of 23; whole conversation in context) | 100% | yes | **ANSWERED_WRONG** | answer (harness agentic-v1) — answer does not match the dataset gold |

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

- **answer: answer (harness) ✗** — answer (harness agentic-v1) — answer does not match the dataset gold
- **answer: infer (harness) ✗** — second answer repeated the miss

Working steps (evidence): add ✓ (memory stored), search ✓ (returned), context ✓ (in reader context) — except where marked ✗ above.

## Question

- **Asked:** When did Melanie run a charity race?
- **Gold:** The sunday before 25 May 2023
- **Our answer:** Melanie ran the charity race on the Saturday before May 25, 2023, specifically on May 20, 2023.

**Judge verdicts**

- `gemini-3.8-flash 3-vote (headline)`: WRONG (votes ['WRONG', 'WRONG', 'WRONG'], seeds [7, 13, 42])
    - vote 1: The generated answer incorrectly states that the race took place on Saturday, May 20, 2023, instead of Sunday (May 21, 2023).
    - vote 2: The generated answer incorrectly identifies the race day as Saturday, May 20, 2023, instead of the Sunday before May 25, 2023 (May 21).
    - vote 3: The generated answer incorrectly specifies Saturday, May 20, 2023, instead of Sunday, May 21, 2023.
- `gpt-4o (second)`: WRONG — {"label": "WRONG"}

## Source turns that hold the answer

_All 23 memories (<= top_k 30) are returned for every question, so evidence coverage is 100% by construction._

- **D2:1** (Melanie, session_2 — 1:14 pm on 25 May, 2023):
  > text: Hey Caroline, since we last chatted, I've had a lot of things happening to me. I ran a charity race for mental health last Saturday – it was really rewarding. Really made me think about taking care of our minds.

## Memories built from those turns

| id | type | ts_valid_start | status (as-of answer) | contains gold? | rank / in context | dump line |
|---|---|---|---|---|---|---|
| `7a960e90…` | decision | 2023-05-25T13:14:00+00:00 | active (frozen) | see text | returned, in ctx yes | `../dump/memories.live.jsonl`:2 |

## What the reader was given (agentic-v1 stages)

- **extract** → ["On May 25, 2023, Melanie stated that she ran a charity race for mental health 'last Saturday'", 'The Saturday prior to Thursday, May 25, 2023 was May 20, 2023']
- **answer** (initial) → Melanie ran the charity race on the Saturday before May 25, 2023, specifically on May 20, 2023.
- **infer** → Melanie ran the charity race on the Saturday before May 25, 2023, specifically on May 20, 2023.
- **verify** → Both candidates are identical, correct, and directly satisfy all requirements based on the extracted facts.
- evidence_status=`inferable`, support_status=`inferable`

## Why (2 sentences)

The source turn D2:1 (2023-05-25, Thu) says Melanie 'ran a charity race ... last Saturday', so the reader answered Saturday 2023-05-20 — correct per the source — but the gold says 'the sunday before 25 May 2023' (May 21), and all judges rejected. The reader resolved the date correctly from the stored evidence, so this is NOT the date-resolution failure the earlier failures.md called it.

**Note:** gold disagrees with the source turn: D2:1 says 'last Saturday' (→ 2023-05-20) while the gold says 'the sunday before 25 May 2023' (2023-05-21); our answer is faithful to the stored source.

## My observation

_(empty)_

## Links

- trace: [`../../../runs/locomo_caura_conv0/traces/conv0_q005_cat2.json`](../../../runs/locomo_caura_conv0/traces/conv0_q005_cat2.json)
- ingest_trace: [`../../../runs/locomo_caura_conv0/ingest_trace.json`](../../../runs/locomo_caura_conv0/ingest_trace.json)
- failures_md: [`../../../results/locomo_caura_conv0/failures.md`](../../../results/locomo_caura_conv0/failures.md)
- question_groups: [`../../../runs/locomo_caura_conv0/question_groups`](../../../runs/locomo_caura_conv0/question_groups)
- results: [`../../../results/locomo_caura_conv0/per_question.json`](../../../results/locomo_caura_conv0/per_question.json)
- this record: [`conv0_q005_cat2.json`](conv0_q005_cat2.json)
