# conv0_q085_cat4 — single-hop (locomo)

_Generated from `conv0_q085_cat4.json` by `scripts/gen_question.py`._

## Summary

| judge(s) failed | answer-mem rank | coverage | in context? | label | failed_operation |
|---|---|---|---|---|---|
| gemini-3.8-flash 3-vote (headline) | returned (1 of 23; whole conversation in context) | 100% | yes | **JUDGED_WRONG** | judge (headline gemini-3.8-flash 3-vote) |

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
  ans["answer: answer (harness) ✓"]
  ext --> ans
  inf["answer: infer (harness) ✓"]
  ans --> inf
  ver["answer: verify (harness) ✓"]
  inf --> ver
  jdg["judge (harness) ✗"]
  ver --> jdg
  classDef fail fill:#ffd6d6,stroke:#c00,stroke-width:2px;
  class jdg fail;
```

## This part didn't work

- **judge (harness) ✗** — judge (headline gemini-3.8-flash 3-vote)

Working steps (evidence): add ✓ (memory stored), search ✓ (returned), context ✓ (in reader context) — except where marked ✗ above.

## Question

- **Asked:** What are Caroline's plans for the summer?
- **Gold:** researching adoption agencies
- **Our answer:** Caroline's primary stated plan for the summer was researching adoption agencies to fulfill her dream of having a family and giving a loving home to kids in need. Additionally, Caroline and Melanie discussed planning a special outing or trip just between the two of them that summer to catch up and explore nature.

**Judge verdicts**

- `gemini-3.8-flash 3-vote (headline)`: WRONG (votes ['WRONG', 'WRONG', 'CORRECT'], seeds [7, 13, 42])
    - vote 1: {

    - vote 2: {
  "label": "
    - vote 3: None
- `gpt-4o (second)`: CORRECT — {"label": "CORRECT"}

## Source turns that hold the answer

_All 23 memories (<= top_k 30) are returned for every question, so evidence coverage is 100% by construction._

- **D2:8** (Caroline, session_2 — 1:14 pm on 25 May, 2023):
  > text: Researching adoption agencies — it's been a dream to have a family and give a loving home to kids who need it.

## Memories built from those turns

| id | type | ts_valid_start | status (as-of answer) | contains gold? | rank / in context | dump line |
|---|---|---|---|---|---|---|
| `7a960e90…` | decision | 2023-05-25T13:14:00+00:00 | active (frozen) | yes | returned, in ctx yes | `../dump/memories.live.jsonl`:2 |

## What the reader was given (agentic-v1 stages)

- **extract** → ['On 25 May, 2023, Melanie asked Caroline if she had any fun plans for the summer.', 'Caroline responded that her plan for the summer is researching adoption agencies to fulfill her dream of having a family and giving a loving home to kids in need.', 'On 17 August, 2023, Melanie asked Caroline if she wanted to do a family outing that summer, and Caroline suggested planning something special for the summer just between the two of them to catch up and explore nature.']
- **answer** (initial) → Based on the extracted conversational evidence, Caroline's primary stated plan for the summer was researching adoption agencies to fulfill her dream of having a family and providing a loving home to children in need. Additionally, Caroline and Melanie discussed planning a special trip or outing just between the two of them that summer to catch up and explore nature.
- **infer** → None
- **verify** → Candidate 1 accurately and completely covers both required elements from the extracted facts without introducing ungrounded details.
- evidence_status=`direct`, support_status=`direct`

## Why (2 sentences)

Our answer ('researching adoption agencies') matches the gold exactly and gpt-4o accepted it; the 3-vote headline judge rejected it 1/3. Wrong under the headline judge only, on a correct answer.

## My observation

_(empty)_

## Links

- trace: [`../../../runs/locomo_caura_conv0/traces/conv0_q085_cat4.json`](../../../runs/locomo_caura_conv0/traces/conv0_q085_cat4.json)
- ingest_trace: [`../../../runs/locomo_caura_conv0/ingest_trace.json`](../../../runs/locomo_caura_conv0/ingest_trace.json)
- failures_md: [`../../../results/locomo_caura_conv0/failures.md`](../../../results/locomo_caura_conv0/failures.md)
- question_groups: [`../../../runs/locomo_caura_conv0/question_groups`](../../../runs/locomo_caura_conv0/question_groups)
- results: [`../../../results/locomo_caura_conv0/per_question.json`](../../../results/locomo_caura_conv0/per_question.json)
- this record: [`conv0_q085_cat4.json`](conv0_q085_cat4.json)
