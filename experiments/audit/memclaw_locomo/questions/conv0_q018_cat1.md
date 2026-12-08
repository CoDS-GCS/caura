# conv0_q018_cat1 — multi-hop (locomo)

_Generated from `conv0_q018_cat1.json` by `scripts/gen_question.py`._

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

- **Asked:** Where has Melanie camped?
- **Gold:** beach, mountains, forest
- **Our answer:** Melanie has camped in the mountains, in the forest, and at the beach.

**Judge verdicts**

- `gemini-3.8-flash 3-vote (headline)`: WRONG (votes ['WRONG', 'CORRECT', 'WRONG'], seeds [7, 13, 42])
    - vote 1: {

    - vote 2: The generated answer correctly identifies all three locations (mountains, forest, and beach) mentioned in the gold answer.
    - vote 3: {
  "explanation": "
- `gpt-4o (second)`: CORRECT — {"label": "CORRECT"}

## Source turns that hold the answer

_All 23 memories (<= top_k 30) are returned for every question, so evidence coverage is 100% by construction._

- **D6:16** (Melanie, session_6 — 8:18 pm on 6 July, 2023):
  > text: Glad you have support, Caroline! Unconditional love is so important. Here's a pic of my family camping at the beach. We love it, it brings us closer!
  > image caption: a photo of a family sitting around a campfire on the beach
- **D4:6** (Melanie, session_4 — 10:37 am on 27 June, 2023):
  > text: That sounds great, Caroline! It's awesome having stuff around that make us think of good connections and times. Actually, I just took my fam camping in the mountains last week - it was a really nice time together!
- **D8:32** (Melanie, session_8 — 1:51 pm on 15 July, 2023):
  > text: Yeah, Caroline, my family's been great - their love and support really helped me through tough times. It's awesome! We even went on another camping trip in the forest.
  > image caption: a photo of a man and two children sitting around a campfire

## Memories built from those turns

| id | type | ts_valid_start | status (as-of answer) | contains gold? | rank / in context | dump line |
|---|---|---|---|---|---|---|
| `d477f9fb…` | preference | 2023-07-06T20:18:00+00:00 | active (frozen) | yes | returned, in ctx yes | `../dump/memories.live.jsonl`:7 |
| `cc9e0e4c…` | fact | 2023-06-27T10:37:00+00:00 | active (frozen) | yes | returned, in ctx yes | `../dump/memories.live.jsonl`:5 |
| `ae45c000…` | fact | 2023-07-15T13:51:00+00:00 | active (frozen) | yes | returned, in ctx yes | `../dump/memories.live.jsonl`:10 |

## What the reader was given (agentic-v1 stages)

- **extract** → ['Melanie took her family camping in the mountains around the week prior to 27 June, 2023.', 'Melanie went on a camping trip in the forest with her family prior to 15 July, 2023.', 'Melanie shared a picture of her family camping at the beach on 6 July, 2023.']
- **answer** (initial) → Based on the evidence, Melanie has camped in the mountains, the forest, and at the beach.
- **infer** → None
- **verify** → Candidate 1 correctly identifies all three camping environments mentioned in the extracted facts.
- evidence_status=`direct`, support_status=`direct`

## Why (2 sentences)

Our answer ('mountains, forest, beach') is the gold ('beach, mountains, forest') reordered, and gpt-4o accepted it; the 3-vote headline judge marked it wrong 2/3. Wrong under the headline judge only, on a correct answer.

## My observation

_(empty)_

## Links

- trace: [`../../../runs/locomo_caura_conv0/traces/conv0_q018_cat1.json`](../../../runs/locomo_caura_conv0/traces/conv0_q018_cat1.json)
- ingest_trace: [`../../../runs/locomo_caura_conv0/ingest_trace.json`](../../../runs/locomo_caura_conv0/ingest_trace.json)
- failures_md: [`../../../results/locomo_caura_conv0/failures.md`](../../../results/locomo_caura_conv0/failures.md)
- question_groups: [`../../../runs/locomo_caura_conv0/question_groups`](../../../runs/locomo_caura_conv0/question_groups)
- results: [`../../../results/locomo_caura_conv0/per_question.json`](../../../results/locomo_caura_conv0/per_question.json)
- this record: [`conv0_q018_cat1.json`](conv0_q018_cat1.json)
