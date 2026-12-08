# conv0_q140_cat4 — single-hop (locomo)

_Generated from `conv0_q140_cat4.json` by `scripts/gen_question.py`._

## Summary

| judge(s) failed | answer-mem rank | coverage | in context? | label | failed_operation |
|---|---|---|---|---|---|
| gemini-3.8-flash 3-vote (headline), gpt-4o (second) | returned (1 of 23; whole conversation in context) | 100% | yes | **NEVER_STORED** | add / ingest scope (harness) — image blip_caption not ingested |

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

- **Asked:** What did the posters at the poetry reading say?
- **Gold:** "Trans Lives Matter"
- **Our answer:** Based on the chat history, the exact text, words, or slogans written on the posters at the poetry reading are not specified; it is only noted that Caroline described them as having "so much pride and strength."

**Judge verdicts**

- `gemini-3.8-flash 3-vote (headline)`: WRONG (votes ['WRONG', 'WRONG', 'WRONG'], seeds [7, 13, 42])
    - vote 1: The generated answer incorrectly claims that the text on the posters was not specified instead of stating that they said 'Trans Lives Matter'.
    - vote 2: None
    - vote 3: The generated answer fails to mention the slogan 'Trans Lives Matter' and incorrectly claims the text on the posters was not specified.
- `gpt-4o (second)`: WRONG — {"label": "WRONG"}

## Source turns that hold the answer

_All 23 memories (<= top_k 30) are returned for every question, so evidence coverage is 100% by construction._

- **D17:19** (Caroline, session_17 — 10:31 am on 13 October, 2023):
  > text: It was a transgender poetry reading where transgender people shared their stories through poetry. It was extra special 'cause it was a safe place for self-expression and it was really empowering to hear others share and celebrate their identities.
  > image caption: a photography of a sign that says trans lives matter

## Memories built from those turns

| id | type | ts_valid_start | status (as-of answer) | contains gold? | rank / in context | dump line |
|---|---|---|---|---|---|---|
| `06d78d00…` | task | 2023-10-13T10:31:00+00:00 | active (frozen) | yes | returned, in ctx yes | `../dump/memories.live.jsonl`:20 |

## What the reader was given (agentic-v1 stages)

- **extract** → ['In Session 17 (13 October, 2023), Caroline mentioned going to a transgender poetry reading the previous Friday.', "Melanie commented on the posters, saying 'Those posters are great!'", "Caroline replied, 'The room was electric with energy and support! The posters were amazing, so much pride and strength!'"]
- **answer** (initial) → Based on the chat history, the exact text, words, or slogans written on the posters at the poetry reading are not specified; it is only noted that Caroline described them as having "so much pride and strength."
- **infer** → Based on the chat history (specifically Session 17), the exact text on the posters is not mentioned. Caroline only described them by saying that "The posters were amazing, so much pride and strength!" and that they inspired her to make some art.
- **verify** → Candidate 1 perfectly adheres to the requirements without adding ungrounded details not present in the extracted facts (such as inspiring her to make art).
- evidence_status=`unsupported`, support_status=`unsupported`

## Why (2 sentences)

The gold '"Trans Lives Matter"' is the text on a sign in the caption of turn D17:19 ('a sign that says trans lives matter'); the dialogue text only says a transgender poetry reading was held, so the poster text was never stored. The reader correctly said the exact poster text is not specified.

## My observation

_(empty)_

## Links

- trace: [`../../../runs/locomo_caura_conv0/traces/conv0_q140_cat4.json`](../../../runs/locomo_caura_conv0/traces/conv0_q140_cat4.json)
- ingest_trace: [`../../../runs/locomo_caura_conv0/ingest_trace.json`](../../../runs/locomo_caura_conv0/ingest_trace.json)
- failures_md: [`../../../results/locomo_caura_conv0/failures.md`](../../../results/locomo_caura_conv0/failures.md)
- question_groups: [`../../../runs/locomo_caura_conv0/question_groups`](../../../runs/locomo_caura_conv0/question_groups)
- results: [`../../../results/locomo_caura_conv0/per_question.json`](../../../results/locomo_caura_conv0/per_question.json)
- this record: [`conv0_q140_cat4.json`](conv0_q140_cat4.json)
