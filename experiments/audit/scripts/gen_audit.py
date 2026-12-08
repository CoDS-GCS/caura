#!/usr/bin/env python3
"""Generate the per-run AUDIT.md files and the top-level AUDIT.md.

Reads the generated question JSONs + facts.json + asof_summary.json +
fielddiff.json. All counts are computed from those records.

Usage: gen_audit.py   (from experiments/audit/scripts)
"""
from __future__ import annotations

import glob
import json
import os

HERE = os.path.dirname(__file__)
AUDIT = os.path.abspath(os.path.join(HERE, ".."))
COMMIT = "c3751212"

LABEL_PHASE = {
    "NEVER_STORED": "add",
    "WRONG_VALUE_OR_DATE": "add",
    "DUPLICATE_OR_CONFLICT": "maintenance",
    "NOT_RETRIEVED": "search",
    "RANKED_LOW": "context",
    "ANSWERED_WRONG": "answer",
    "JUDGED_WRONG": "judge",
    "GOLD_DISAGREES_WITH_SOURCE": "judge",
}

SETUP = {
    "lme": {
        "store": "LongMemEval 60q",
        "models": {
            "memory creation": "gpt-5.4-nano (OpenAI) — unpinned fallback "
                               "(authors use Vertex Gemini; deviation)",
            "entity extraction": "gemini-3.1-flash-lite (AI Studio)",
            "embedding": "BAAI/bge-m3 1024-d (local GPU TEI)",
            "reader": "gemini-3.8-flash",
            "judges": "gpt-4o (headline) + gemini-3.5-flash-lite (secondary)",
        },
        "dates_in_text": "yes — content header `[date: <iso> | ... | turn N/M]`",
        "dates_in_context": "yes — compact context keeps the session date line",
        "run": "lme_caura_default_60q_answer2 (answer-only rerun on the "
               "INVALID run's frozen store)",
    },
    "locomo": {
        "store": "LoCoMo conv 0",
        "models": {
            "memory creation": "gemini-3.1-flash-lite (Vertex)",
            "entity extraction": "gemini-3.1-flash-lite (AI Studio)",
            "embedding": "BAAI/bge-m3 1024-d (local GPU TEI)",
            "reader": "gemini-3.8-flash (thinking 2048)",
            "judges": "gemini-3.8-flash 3-vote (headline, seeds 7/13/42) + "
                      "gpt-4o (second)",
        },
        "dates_in_text": "yes — content header `[Session N — <time> on <date>]`",
        "dates_in_context": "yes",
        "run": "locomo_caura_conv0 (152 scored Q, cat 1-4)",
    },
}


def load_questions(store):
    d = os.path.join(AUDIT, f"memclaw_{store}", "questions")
    out = []
    for f in sorted(glob.glob(os.path.join(d, "*.json"))):
        out.append(json.load(open(f)))
    return out


def phase_counts(qs):
    c = {"add": 0, "maintenance": 0, "search": 0, "context": 0,
         "answer": 0, "judge": 0}
    for q in qs:
        c[LABEL_PHASE[q["label"]]] += 1
    return c


def pipeline_diagram(qs):
    """README pipeline nodes annotated with how many failed questions broke."""
    pc = phase_counts(qs)
    nodes = [
        ("add", f"add (governance→creation→embed→dedup→store→entity): {pc['add']}"),
        ("mnt", f"maintenance: {pc['maintenance']}"),
        ("search", f"search (scored_search + entity boost): {pc['search']}"),
        ("ctx", f"context assembly: {pc['context']}"),
        ("ans", f"answer (extract→answer→infer→verify): {pc['answer']}"),
        ("jdg", f"judge: {pc['judge']}"),
    ]
    out = ["```mermaid", "flowchart LR"]
    prev = None
    red = []
    for nid, lbl in nodes:
        out.append(f'  {nid}["{lbl}"]')
        if prev:
            out.append(f"  {prev} --> {nid}")
        prev = nid
    for nid, key in [("add", "add"), ("mnt", "maintenance"),
                     ("search", "search"), ("ctx", "context"),
                     ("ans", "answer"), ("jdg", "judge")]:
        if pc[key] > 0:
            red.append(nid)
    out.append("  classDef fail fill:#ffd6d6,stroke:#c00,stroke-width:2px;")
    if red:
        out.append("  class " + ",".join(red) + " fail;")
    out.append("```")
    return "\n".join(out)


def label_x_judge(qs):
    """Counts of label x which judge failed."""
    from collections import Counter
    c = Counter()
    for q in qs:
        jf = tuple(sorted(k for k, v in q["verdicts"].items()
                          if not v.get("correct")))
        c[(q["label"], jf)] += 1
    return c


def one_line(q):
    return q["why"].split(". ")[0] + "."


def rel_q(store, qid):
    return f"questions/{qid}.md"


def index_table(qs, store):
    L = ["| qid | type | judge(s) failed | label | failed_operation | "
         "answer-mem rank | coverage | one-line cause | page |",
         "|---|---|---|---|---|---|---|---|---|"]
    for q in qs:
        jf = ", ".join(k.split(" (")[0] for k, v in q["verdicts"].items()
                       if not v.get("correct")) or "—"
        cov = "100%" if q.get("coverage") == 1 else (
            f"{q['coverage']*100:.0f}%" if q.get("coverage") is not None else "—")
        rank = str(q.get("answer_memory_rank"))[:30]
        L.append(f"| [{q['question_id']}]({rel_q(store, q['question_id'])}) | "
                 f"{q['question_type']} | {jf} | {q['label']} | "
                 f"{q['failed_operation'][:48]} | {rank} | {cov} | "
                 f"{one_line(q)[:90]} | "
                 f"[md]({rel_q(store, q['question_id'])}) |")
    return "\n".join(L)


def counts_block(qs):
    from collections import Counter
    labels = Counter(q["label"] for q in qs)
    phases = phase_counts(qs)
    L = ["**Label counts:** " + ", ".join(f"{k} {v}" for k, v in
                                          sorted(labels.items(), key=lambda x: -x[1]))]
    L.append("")
    L.append("**failed_operation (phase) counts:** " +
             ", ".join(f"{k} {v}" for k, v in phases.items() if v))
    L.append("")
    L.append("**label × judge(s) failed:**")
    L.append("")
    L.append("| label | judge(s) failed | n |")
    L.append("|---|---|---|")
    for (lab, jf), n in sorted(label_x_judge(qs).items()):
        L.append(f"| {lab} | {', '.join(j.split(' (')[0] for j in jf) or '—'} | {n} |")
    return "\n".join(L)


def updates_block(store):
    if store == "locomo":
        return ("Store is **frozen**: 0 conflicts, 0 status changes, 0 "
                "supersedes, 0 deletions (all 23 memories `active`). The reset "
                "before ingest removed nothing (agent was empty; no "
                "`agent_tombstones`). See [README §5](../README.md).")
    asof = json.load(open(os.path.join(AUDIT, "memclaw_lme", "asof_summary.json")))
    fd = json.load(open(os.path.join(AUDIT, "memclaw_lme", "fielddiff.json")))
    return (
        f"Dump→live, the **only field that changed is `status`** "
        f"({fd['per_column_rows_differing']['status']} of "
        f"{fd['common_ids']} rows); content/type/title/summary/weight/embedding/"
        f"dates/deletions are identical. All mutations are **post-dump** "
        f"background workers. **As of the answer window** "
        f"({asof['window']['start']} → {asof['window']['end']}): "
        f"{asof['asof_status_counts'].get('active', 0)} active, "
        f"{asof['asof_status_counts'].get('conflicted', 0)} conflicted, "
        f"{asof['asof_status_counts'].get('outdated', 0)} outdated. "
        f"**{asof['changed_status_in_window']} memories changed status DURING "
        f"the answer window** — so the run's \"store frozen during answer2\" "
        f"claim does not strictly hold (none of them are audited-question "
        f"answer memories). Entity graph at answer time ≈ "
        f"{asof['entity_graph_at_answer']['entities_created_before_end']} "
        f"entities. See [README §5](../README.md).")


def per_run(store):
    qs = load_questions(store)
    s = SETUP[store]
    L = [f"# AUDIT — {s['store']}", ""]
    L.append(f"_Generated by `scripts/gen_audit.py` from the "
             f"`questions/*.json` records._")
    L.append("")
    L.append("## Setup")
    L.append("")
    L.append(f"- **commit:** `{COMMIT}` · **run:** `{s['run']}`")
    for k, v in s["models"].items():
        L.append(f"- **{k}:** {v}")
    L.append(f"- **dates in stored text:** {s['dates_in_text']}")
    L.append(f"- **dates in reader context:** {s['dates_in_context']}")
    L.append("")
    L.append(f"## Pipeline — where the {len(qs)} failed questions broke")
    L.append("")
    L.append(pipeline_diagram(qs))
    L.append("")
    L.append("## Stores")
    L.append("")
    L.append(f"Dump + schema: [`dump/`](dump/), "
             f"[`dump/schema.md`](dump/schema.md).")
    if store == "locomo":
        L.append("")
        L.append("**Coverage note:** all 23 memories (≤ top_k 30) are returned "
                 "for every question, so evidence coverage is **100% by "
                 "construction** — retrieval does no selection on conv 0.")
    L.append("")
    L.append("## Updates & deletes (this run)")
    L.append("")
    L.append(updates_block(store))
    L.append("")
    L.append("## Counts")
    L.append("")
    L.append(counts_block(qs))
    L.append("")
    L.append("## Index")
    L.append("")
    L.append(index_table(qs, store))
    L.append("")
    out = os.path.join(AUDIT, f"memclaw_{store}", "AUDIT.md")
    open(out, "w").write("\n".join(L) + "\n")
    print("wrote", out, f"({len(qs)} questions)")
    return qs


def top_level(lme_qs, loc_qs):
    from collections import Counter
    L = ["# AUDIT — MemClaw (Caura), Week 2, both runs", ""]
    L.append("_Generated by `scripts/gen_audit.py`._")
    L.append("")
    L.append("Two valid runs audited: **LongMemEval 60q** "
             "([`memclaw_lme/AUDIT.md`](memclaw_lme/AUDIT.md), 9 failed) and "
             "**LoCoMo conv 0** "
             "([`memclaw_locomo/AUDIT.md`](memclaw_locomo/AUDIT.md), 17 failed). "
             "Data model + pipeline + retrieval formula: "
             "[`README.md`](README.md).")
    L.append("")
    L.append("> **Mem0's parallel audit lives in the mem0 repo, not here.**")
    L.append("")

    # label x run
    ll = Counter(q["label"] for q in lme_qs)
    lc = Counter(q["label"] for q in loc_qs)
    labels = sorted(set(ll) | set(lc))
    L.append("## Label × run")
    L.append("")
    L.append("| label | LongMemEval | LoCoMo |")
    L.append("|---|---:|---:|")
    for lab in labels:
        L.append(f"| {lab} | {ll.get(lab, 0)} | {lc.get(lab, 0)} |")
    L.append(f"| **total** | **{len(lme_qs)}** | **{len(loc_qs)}** |")
    L.append("")

    # failed_op (phase) x run
    pl = phase_counts(lme_qs)
    pc = phase_counts(loc_qs)
    L.append("## failed_operation (phase) × run")
    L.append("")
    L.append("| phase | LongMemEval | LoCoMo |")
    L.append("|---|---:|---:|")
    for ph in ["add", "maintenance", "search", "context", "answer", "judge"]:
        L.append(f"| {ph} | {pl[ph]} | {pc[ph]} |")
    L.append("")

    # side-by-side pipeline diagrams
    L.append("## Pipeline — failures by step, both runs")
    L.append("")
    L.append("**LongMemEval:**")
    L.append("")
    L.append(pipeline_diagram(lme_qs))
    L.append("")
    L.append("**LoCoMo:**")
    L.append("")
    L.append(pipeline_diagram(loc_qs))
    L.append("")

    # update/delete counts per run
    asof = json.load(open(os.path.join(AUDIT, "memclaw_lme", "asof_summary.json")))
    fd = json.load(open(os.path.join(AUDIT, "memclaw_lme", "fielddiff.json")))
    L.append("## Updates & deletes per run")
    L.append("")
    L.append("| | LongMemEval | LoCoMo |")
    L.append("|---|---|---|")
    L.append(f"| field changes dump→live | only `status` "
             f"({fd['per_column_rows_differing']['status']} rows) | n/a (no dump) |")
    L.append(f"| conflicted (dump → as-of answer → live) | 0 → "
             f"{asof['asof_status_counts'].get('conflicted',0)} → "
             f"{asof['current_status_counts'].get('conflicted',0)} | 0 |")
    L.append(f"| outdated (dump → as-of → live) | 0 → "
             f"{asof['asof_status_counts'].get('outdated',0)} → "
             f"{asof['current_status_counts'].get('outdated',0)} | 0 |")
    L.append(f"| deletions (soft) | 2900 (harness re-ingest) | 0 |")
    L.append(f"| status changes DURING answer window | "
             f"{asof['changed_status_in_window']} | 0 (frozen) |")
    L.append("")
    L.append("## New labels introduced")
    L.append("")
    an = json.load(open(os.path.join(HERE, "analysis.json")))
    if an["_new_labels"]:
        for k, v in an["_new_labels"].items():
            L.append(f"- **{k}** — {v}")
    else:
        L.append("**None.** Every failed question fits the standard labels "
                 "(NEVER_STORED, NOT_RETRIEVED, RANKED_LOW, ANSWERED_WRONG, "
                 "JUDGED_WRONG). Cases where the dataset gold disagrees with "
                 "the stored source turn are labelled ANSWERED_WRONG with a "
                 "`note` recording the gold/source conflict (q005, q138).")
    L.append("")
    L.append("## Contradictions with the earlier failures.md")
    L.append("")
    L.append("- **LoCoMo q005** was called a date-resolution failure; the "
             "reader resolved 'last Saturday' → 2023-05-20 **correctly** from "
             "source turn D2:1, while the gold says Sunday (May 21). → "
             "**ANSWERED_WRONG** with a note that the gold disagrees with the "
             "source — not a reader date-resolution failure.")
    L.append("- **LME 71017277** was called a date-resolution failure; the "
             "reader's extract stage resolved the Saturday and named the aunt "
             "correctly, then refused to treat a crystal chandelier as "
             "'jewelry'. → **ANSWERED_WRONG** (answer stage), not date "
             "resolution or retrieval.")
    L.append("- **LoCoMo q138** gold attributes a painting to Caroline that the "
             "source says Melanie shared → **ANSWERED_WRONG** with a gold/"
             "source-conflict note (our answer was the faithful one).")
    L.append("- **LoCoMo q110/q112/q133/q140** were 'retrieved_wrong_answer' "
             "in the run; the gold details are image **blip_captions never "
             "ingested** (dataset.py:104 builds chunk text from "
             "`{speaker}: {text}` only; field handling adapted from the "
             "authors' caura-ai/caura-locomo) → **NEVER_STORED**, inherited "
             "ingest scope.")
    L.append("- **LME 10d9b85a** was 'not_stored'; the required turn **is "
             "stored**, passes the `vec_sim>=0.3` floor (vec_sim 0.42) and is a "
             "server candidate (~#63/885 by score), but the budget-governed "
             "sibling-expansion filled the `--context-budget 150000` with ~7 "
             "higher-scoring sessions first → **RANKED_LOW** (context assembly), "
             "not a min_similarity drop.")
    L.append("")
    out = os.path.join(AUDIT, "AUDIT.md")
    open(out, "w").write("\n".join(L) + "\n")
    print("wrote", out)


def main():
    lme = per_run("lme")
    loc = per_run("locomo")
    top_level(lme, loc)


if __name__ == "__main__":
    main()
