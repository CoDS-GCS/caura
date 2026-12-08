# conv0_q034_cat1 — multi-hop (locomo)

_Generated from `conv0_q034_cat1.json` by `scripts/gen_question.py`._

## Summary

| judge(s) failed | answer-mem rank | coverage | in context? | label | failed_operation |
|---|---|---|---|---|---|
| gpt-4o (second) | returned (1 of 23; whole conversation in context) | 100% | yes | **JUDGED_WRONG** | judge (second judge gpt-4o) |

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

- **judge (harness) ✗** — judge (second judge gpt-4o)

Working steps (evidence): add ✓ (memory stored), search ✓ (returned), context ✓ (in reader context) — except where marked ✗ above.

## Question

- **Asked:** What events has Caroline participated in to help children?
- **Gold:** Mentoring program, school speech
- **Our answer:** Based on the provided facts, Caroline has participated in the following events and activities to help children:

* **LGBTQ Youth Mentorship Program:** She joined a mentorship program where she mentored a transgender teen to help build confidence and positive strategies, which included attending an LGBT pride event with her mentee.
* **LGBTQ+ Youth Center Volunteering:** She volunteered at an LGBTQ+ youth center, where she offered guidance and support to young people, shared her story, and helped organize a talent show for the kids.

**Judge verdicts**

- `gemini-3.8-flash 3-vote (headline)`: CORRECT (votes ['CORRECT', 'CORRECT', 'WRONG'], seeds [7, 13, 42])
    - vote 1: The generated answer correctly identifies the mentoring program, which directly aligns with a key part of the gold answer.
    - vote 2: None
    - vote 3: {
  
- `gpt-4o (second)`: WRONG — {"label": "WRONG"}

## Source turns that hold the answer

_All 23 memories (<= top_k 30) are returned for every question, so evidence coverage is 100% by construction._

- **D9:2** (Caroline, session_9 — 2:31 pm on 17 July, 2023):
  > text: Hey Melanie! That sounds great! Last weekend I joined a mentorship program for LGBTQ youth - it's really rewarding to help the community.
- **D3:3** (Caroline, session_3 — 7:55 pm on 9 June, 2023):
  > text: Thanks, Mel! Your backing really means a lot. I felt super powerful giving my talk. I shared my own journey, the struggles I had and how much I've developed since coming out. It was wonderful to see how the audience related to what I said and how it inspired them to be better allies. Conversations a

## Memories built from those turns

| id | type | ts_valid_start | status (as-of answer) | contains gold? | rank / in context | dump line |
|---|---|---|---|---|---|---|
| `bf8b09f4…` | task | 2023-07-17T14:31:00+00:00 | active (frozen) | yes | returned, in ctx yes | `../dump/memories.live.jsonl`:11 |
| `34a7361b…` | fact | 2023-06-09T19:55:00+00:00 | active (frozen) | see text | returned, in ctx yes | `../dump/memories.live.jsonl`:3 |

## What the reader was given (agentic-v1 stages)

- **extract** → ['Caroline joined a mentorship program for LGBTQ youth where she mentored a transgender teen to build confidence and positive strategies, and attended an LGBT pride event with her mentee.', 'Caroline volunteered at an LGBTQ+ youth center, sharing her story, offering support to young people, and helping organize a talent show for the kids.']
- **answer** (initial) → Based on the provided facts, Caroline has participated in the following events and activities to help children:

* **LGBTQ Youth Mentorship Program:** She joined a mentorship program where she mentored a transgender teen to help build confidence and positive strategies, which included attending an LGBT pride event with her mentee.
* **LGBTQ+ Youth Center Volunteering:** She volunteered at an LGBTQ+ youth center, where she offered guidance and support to young people, shared her story, and helped organize a talent show for the kids.
- **infer** → None
- **verify** → Candidate 1 directly and accurately covers all required facts without omissions or hallucinations.
- evidence_status=`direct`, support_status=`direct`

## Why (2 sentences)

Coverage 100%; our answer named the mentorship program and more, which the headline 3-vote judge accepted (2/3) but gpt-4o rejected as not matching 'mentoring program, school speech'. Wrong under the second judge only; the answer is at most incomplete, not retrieval-caused.

## My observation

_(empty)_

## Links

- trace: [`../../../runs/locomo_caura_conv0/traces/conv0_q034_cat1.json`](../../../runs/locomo_caura_conv0/traces/conv0_q034_cat1.json)
- ingest_trace: [`../../../runs/locomo_caura_conv0/ingest_trace.json`](../../../runs/locomo_caura_conv0/ingest_trace.json)
- failures_md: [`../../../results/locomo_caura_conv0/failures.md`](../../../results/locomo_caura_conv0/failures.md)
- question_groups: [`../../../runs/locomo_caura_conv0/question_groups`](../../../runs/locomo_caura_conv0/question_groups)
- results: [`../../../results/locomo_caura_conv0/per_question.json`](../../../results/locomo_caura_conv0/per_question.json)
- this record: [`conv0_q034_cat1.json`](conv0_q034_cat1.json)
