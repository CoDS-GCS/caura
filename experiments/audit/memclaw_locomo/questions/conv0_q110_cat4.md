# conv0_q110_cat4 — single-hop (locomo)

_Generated from `conv0_q110_cat4.json` by `scripts/gen_question.py`._

## Summary

| judge(s) failed | answer-mem rank | coverage | in context? | label | failed_operation |
|---|---|---|---|---|---|
| gpt-4o (second) | returned (1 of 23; whole conversation in context) | 100% | yes | **NEVER_STORED** | add / ingest scope (harness) — image blip_caption not ingested |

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
  row["add: store row ✗<br/><i>memory id(s)</i>"]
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
  jdg["judge (harness) ✓"]
  ver --> jdg
  classDef fail fill:#ffd6d6,stroke:#c00,stroke-width:2px;
  class row fail;
```

## This part didn't work

- **add: store row ✗** — add / ingest scope (harness) — image blip_caption not ingested

Working steps (evidence): add ✓ (memory stored), search ✓ (returned), context ✓ (in reader context) — except where marked ✗ above.

## Question

- **Asked:** What kind of pot did Mel and her kids make with clay?
- **Gold:** a cup with a dog face on it
- **Our answer:** Mel and her kids made a cup during their pottery workshop.

**Judge verdicts**

- `gemini-3.8-flash 3-vote (headline)`: CORRECT (votes ['CORRECT', 'CORRECT', 'CORRECT'], seeds [7, 13, 42])
    - vote 1: {
  "explanation": "The generated answer correctly identifies that they made a cup
    - vote 2: The generated answer correctly identifies that they made a cup, capturing the primary item described in the gold answer.
    - vote 3: The generated answer correctly identifies that they made a cup, matching the primary object described in the gold answer.
- `gpt-4o (second)`: WRONG — {"label": "WRONG"}

## Source turns that hold the answer

_All 23 memories (<= top_k 30) are returned for every question, so evidence coverage is 100% by construction._

- **D8:4** (Melanie, session_8 — 1:51 pm on 15 July, 2023):
  > text: The kids loved it! They were so excited to get their hands dirty and make something with clay. It was special to watch their creativity and imagination come to life, they made this!
  > image caption: a photo of a cup with a dog face on it ← gold is here, NOT in the dialogue text (caption never ingested)

## Memories built from those turns

| id | type | ts_valid_start | status (as-of answer) | contains gold? | rank / in context | dump line |
|---|---|---|---|---|---|---|
| `c9a04ce0…` | preference | 2023-07-15T13:51:00+00:00 | active (frozen) | caption-only (NOT stored) | returned, in ctx yes | `../dump/memories.live.jsonl`:9 |

## What the reader was given (agentic-v1 stages)

- **extract** → ['On 15 July 2023, Melanie mentioned that the previous Friday she took her kids to a pottery workshop where they all made their own pots with clay.', "Melanie shared a photo of what they made, saying 'they made this!' and Caroline responded with 'Aww, that's so sweet! That cup is so cute.'"]
- **answer** (initial) → Based on the extracted conversational evidence, Mel and her kids made a cup during their pottery workshop.
- **infer** → Based on the conversation, Mel and her kids made a cup during their pottery workshop.
- **verify** → Both candidates correctly identified that they made a cup based on Caroline's reaction to the photo, but removing conversational filler provides a more direct and natural answer.
- evidence_status=`inferable`, support_status=`inferable`

## Why (2 sentences)

The gold 'a cup with a dog face on it' lives only in the image caption of turn D8:4 ('a photo of a cup with a dog face on it'); the dialogue text only says they made pots with clay, so 'dog face' was never in the store. The reader correctly reported 'a cup' from the text; the detail was never stored because the harness ingested dialogue text, not the 116 conv0 blip_captions.

## My observation

_(empty)_

## Links

- trace: [`../../../runs/locomo_caura_conv0/traces/conv0_q110_cat4.json`](../../../runs/locomo_caura_conv0/traces/conv0_q110_cat4.json)
- ingest_trace: [`../../../runs/locomo_caura_conv0/ingest_trace.json`](../../../runs/locomo_caura_conv0/ingest_trace.json)
- failures_md: [`../../../results/locomo_caura_conv0/failures.md`](../../../results/locomo_caura_conv0/failures.md)
- question_groups: [`../../../runs/locomo_caura_conv0/question_groups`](../../../runs/locomo_caura_conv0/question_groups)
- results: [`../../../results/locomo_caura_conv0/per_question.json`](../../../results/locomo_caura_conv0/per_question.json)
- this record: [`conv0_q110_cat4.json`](conv0_q110_cat4.json)
