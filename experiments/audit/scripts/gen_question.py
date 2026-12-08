#!/usr/bin/env python3
"""Build questions/<qid>.json then questions/<qid>.md for a failed question.

Unified for both stores. Reads ONLY recorded evidence:
  dataset, run trace, run hypotheses (LME), ingest_trace (LoCoMo),
  the JSONL dumps, asof_status.json (LME as-of-answer status), and
  analysis.json (the audit's per-question label / failed_op / why).

The .md is generated from the .json. Counts, coverage, ranks and as-of
status are computed from recorded data; the label/why are the audit's
analytic call, carried in analysis.json and shown with its evidence.

Usage:
  gen_question.py lme    <qid> --run <dir>
  gen_question.py locomo <qid> --run <dir>
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os

HERE = os.path.dirname(__file__)
AUDIT = os.path.abspath(os.path.join(HERE, ".."))
LME_DATASET = "experiments/harness/longmemeval/data/longmemeval_s_cleaned.json"
LOCOMO_DATASET = "experiments/harness/locomo/data/locomo10.json"
ANALYSIS = json.load(open(os.path.join(HERE, "analysis.json")))

# pipeline node order shared with the README diagram
NODES = [
    ("gov", "add: governance"), ("mc", "add: memory-creation LLM"),
    ("emb", "add: embedding"), ("dd", "add: de-duplication"),
    ("row", "add: store row"), ("ent", "add: entity linking (async)"),
    ("mnt", "maintenance"), ("qemb", "search: query embedding"),
    ("ss", "search: memory_scored_search"), ("eb", "search: entity boost"),
    ("ctx", "context assembly (harness)"), ("ext", "answer: extract (harness)"),
    ("ans", "answer: answer (harness)"), ("inf", "answer: infer (harness)"),
    ("ver", "answer: verify (harness)"), ("jdg", "judge (harness)"),
]


def index_jsonl(path):
    by_id, line_of = {}, {}
    for i, ln in enumerate(open(path), 1):
        d = json.loads(ln)
        by_id[d["id"]] = d
        line_of[d["id"]] = i
    return by_id, line_of


def pipeline_status(label, failed_op, maint_note):
    """Mark each node worked/failed/not-reached from the label."""
    st = {k: ["worked", ""] for k, _ in NODES}
    st["mnt"][1] = maint_note
    red = []
    if label == "NEVER_STORED":
        st["row"] = ["failed", failed_op]
        red = ["row"]
        st["jdg"][1] = "correctly rejected an answer that lacked the never-stored detail"
    elif label == "NOT_RETRIEVED":
        st["ss"] = ["failed", failed_op]
        red = ["ss"]
    elif label == "RANKED_LOW":
        st["ctx"] = ["failed", failed_op]
        red = ["ctx"]
    elif label in ("ANSWERED_WRONG",):
        st["ans"] = ["failed", failed_op]
        st["inf"] = ["failed", "second answer repeated the miss"]
        red = ["ans", "inf"]
        st["jdg"][1] = "correctly rejected"
    elif label == "JUDGED_WRONG":
        st["jdg"] = ["failed", failed_op]
        red = ["jdg"]
        st["ans"][1] = "answer faithful to evidence/gold-in-meaning"
    return st, red


def mermaid(st, red, per_node_tables):
    out = ["```mermaid", "flowchart TD"]
    prev = None
    for nid, lbl in NODES:
        sym = {"worked": "✓", "failed": "✗", "not reached": "–"}[st[nid][0]]
        tab = per_node_tables.get(nid, "")
        extra = f"<br/><i>{tab}</i>" if tab else ""
        out.append(f'  {nid}["{lbl} {sym}{extra}"]')
        if prev:
            out.append(f"  {prev} --> {nid}")
        prev = nid
    out.append("  classDef fail fill:#ffd6d6,stroke:#c00,stroke-width:2px;")
    if red:
        out.append("  class " + ",".join(red) + " fail;")
    out.append("```")
    return "\n".join(out)


# ------------------------------- LME --------------------------------------

def build_lme(qid, run_dir):
    data = json.load(open(LME_DATASET))
    rows = data if isinstance(data, list) else data["data"]
    entry = [r for r in rows if str(r["question_id"]) == qid][0]
    trace = json.load(open(os.path.join(run_dir, "traces", f"{qid}.json")))
    hyp = None
    for ln in open(os.path.join(run_dir, "outputs", "hypotheses.jsonl")):
        if f'"{qid}"' in ln and json.loads(ln).get("question_id") == qid:
            hyp = json.loads(ln)
            break
    # cite line numbers in the combined after-ingestion dump for the 9
    # audited agents (memclaw_lme/dump/memories.dump.jsonl)
    dj = os.path.join(AUDIT, "memclaw_lme", "dump", "memories.dump.jsonl")
    by_id, line_of = index_jsonl(dj)
    asof = json.load(open(os.path.join(AUDIT, "memclaw_lme", "asof_status.json")))

    retrieved = trace["search"]["retrieved"]
    context = hyp["context"]
    pt = hyp.get("pipeline_trace", {})

    # gold turns -> memory
    sids = entry.get("haystack_session_ids", [])
    dates = entry.get("haystack_dates", [])
    source = []
    for si, sess in enumerate(entry["haystack_sessions"]):
        for ti, t in enumerate(sess):
            if t.get("has_answer"):
                sd = dates[si] if si < len(dates) else ""
                iso = sd.split(" ")[0].replace("/", "-")
                mem = _match_lme(iso, ti + 1, by_id)
                source.append(_lme_src(entry, sd, sids[si] if si < len(sids) else None,
                                       ti + 1, t, mem, retrieved, context,
                                       line_of, asof, dj))
    ranks = [s["memory"]["rank"] for s in source
             if s.get("memory") and isinstance(s["memory"]["rank"], int)]
    answer_rank = min(ranks) if ranks else "NOT RETRIEVED"
    in_ctx = any(s.get("memory") and s["memory"]["in_context"] for s in source)
    ev = trace.get("evidence_coverage", {})
    coverage = (ev.get("gold_turns_present", 0) / ev["gold_turns"]
                if ev.get("gold_turns") else None)
    an = ANALYSIS["lme"][qid]
    # maintenance note = as-of status of the answer memories
    asof_notes = []
    for s in source:
        m = s.get("memory")
        if m and m.get("asof"):
            asof_notes.append(f"{m['id'][:8]}={m['asof']['as_of']}")
    maint = "answer memory as-of answer: " + (", ".join(asof_notes) or "n/a")
    st, red = pipeline_status(an["label"], an["failed_op"], maint)
    # not-reached: if NOT_RETRIEVED, the missing turn never reached answer stage
    rec = dict(
        question_id=qid, store="lme", question_type=entry["question_type"],
        question=entry["question"], question_date=entry.get("question_date"),
        gold_answer=entry["answer"], our_answer=trace.get("prediction"),
        verdicts=trace.get("verdicts"), source_turns=source,
        answer_memory_rank=answer_rank, answer_memory_in_context=in_ctx,
        coverage=coverage, evidence_coverage_recorded=ev,
        retrieval=_retr(retrieved, source),
        reader_pipeline_trace=_reader(pt, hyp),
        context_chars=trace.get("context", {}).get("chars"),
        asof_answer_memories=asof_notes,
        pipeline_status={k: st[k] for k, _ in NODES},
        pipeline_red=red,
        label=an["label"], failed_operation=an["failed_op"],
        why=an["why"], note=an.get("note", ""), my_observation="",
        links=_links_lme(qid, run_dir, dj),
    )
    return rec



def _match_lme(iso, turn, by_id):
    want = f"turn {turn}/"
    for mid, m in by_id.items():
        c = m.get("content", "")
        if c.startswith("[date: "):
            hdr = c.split("]", 1)[0]
            if iso and iso in hdr and want in hdr:
                return m
    return None


def _lme_src(entry, sd, sid, turn, t, mem, retrieved, context, line_of, asof, dj):
    rec = {"dataset_session_id": sid, "session_date": sd,
           "turn_index_header": turn, "role": t.get("role"),
           "text": t.get("content")}
    if mem is None:
        rec["stored"] = False
        rec["memory"] = None
        return rec
    mid = mem["id"]
    rank, score, kind = _rank(mid, retrieved)
    body = mem["content"].split("]\n", 1)[-1][:60].strip()
    rec["stored"] = True
    rec["memory"] = {
        "id": mid, "memory_type": mem["memory_type"], "status": mem["status"],
        "ts_valid_start": mem["ts_valid_start"], "created_at": mem["created_at"],
        "weight": mem["weight"],
        "contains_gold": str(entry["answer"]).lower() in mem["content"].lower(),
        "rank": rank if rank >= 0 else "NOT RETRIEVED",
        "retrieval_kind": kind,
        "in_context": bool(body) and body in context,
        "dump_line": line_of.get(mid),
        "dump_file": "../dump/memories.dump.jsonl",
        "asof": asof.get(mid),
    }
    return rec


def _rank(mid, retrieved):
    for i, r in enumerate(retrieved):
        if r.get("id") == mid:
            sc = r.get("score")
            return i, sc, ("seed score %.4f" % sc if sc is not None
                           else "sibling-expanded (no recorded score)")
    return -1, None, "NOT RETRIEVED"


def _retr(retrieved, source):
    ids = {s["memory"]["id"] for s in source if s.get("memory")}
    return {
        "retrieved_count": len(retrieved),
        "scored_seeds": sum(1 for r in retrieved if r.get("score") is not None),
        "note": "harness retrieved list is sibling-grouped; the server score "
                "is recorded only for the session-representative seed turns, so "
                "list position is NOT a score rank. 'in context?' is the "
                "decisive retrieval signal.",
        "full_list": [
            {"pos": i, "score": r.get("score"), "memory_type": r.get("memory_type"),
             "title": r.get("title"), "is_answer_memory": r.get("id") in ids}
            for i, r in enumerate(retrieved)],
    }


def _reader(pt, hyp):
    return {
        "pipeline": pt.get("pipeline"),
        "evidence_status": pt.get("evidence_status"),
        "support_status": pt.get("support_status"),
        "facts": pt.get("facts"),
        "initial_answer": pt.get("initial_answer"),
        "inference_answer": pt.get("inference_answer"),
        "verifier_reason": pt.get("verifier_reason"),
        "stages_run": [c.get("stage") for c in
                       (hyp or {}).get("reader_usage", {}).get("calls", [])],
    }


def _links_lme(qid, run_dir, dj):
    rel = lambda p: os.path.relpath(p, start=os.path.join(
        AUDIT, "memclaw_lme", "questions"))
    return {
        "trace": rel(os.path.join(run_dir, "traces", f"{qid}.json")),
        "hypotheses": rel(os.path.join(run_dir, "outputs", "hypotheses.jsonl")),
        "failures_md": rel("experiments/results/lme_caura_60q/failures.md"),
        "question_groups": rel(os.path.join(run_dir, "question_groups")),
        "results": rel("experiments/results/lme_caura_60q/per_question.json"),
        "agent_memories_dump": "../dump/memories.dump.jsonl",
    }


# ------------------------------ LoCoMo ------------------------------------

def build_locomo(qid, run_dir):
    trace = json.load(open(os.path.join(run_dir, "traces", f"{qid}.json")))
    ds = json.load(open(LOCOMO_DATASET))[0]
    co = ds["conversation"]
    dia = {}
    sess_date = {}
    for k, v in co.items():
        if k.endswith("date_time"):
            sess_date[k.replace("_date_time", "")] = v
        if isinstance(v, list):
            for t in v:
                if isinstance(t, dict) and t.get("dia_id"):
                    dia[t["dia_id"]] = (t, k)
    it = json.load(open(os.path.join(run_dir, "ingest_trace.json")))
    dj = os.path.join(AUDIT, "memclaw_locomo", "dump", "memories.live.jsonl")
    mems = [json.loads(l) for l in open(dj)]
    line_of = {m["id"]: i for i, m in enumerate(
        (json.loads(l) for l in open(dj)), 1)}

    def chunk_for(did):
        for m in it["memories"]:
            if did in m["dia_ids"]:
                return m
        return None

    def mem_for_text(text):
        probe = text[:40]
        for i, m in enumerate(mems, 1):
            if probe and probe in m["content"]:
                return m, i
        return None, None

    source = []
    for did in trace["evidence"]["evidence_dia_ids"]:
        t, sesskey = dia.get(did, ({}, None))
        ch = chunk_for(did)
        mem, line = mem_for_text(t.get("text", "")) if t.get("text") else (None, None)
        gold = str(trace["gold_answer"]).lower()
        text = (t.get("text") or "")
        cap = (t.get("blip_caption") or "")
        # gold located in dialogue text vs image caption only
        gold_in_text = any(w in text.lower() for w in _keywords(gold))
        gold_in_caption = bool(cap) and any(w in cap.lower() for w in _keywords(gold))
        source.append({
            "dia_id": did, "session": sesskey,
            "session_date": sess_date.get(sesskey),
            "speaker": t.get("speaker"), "text": text,
            "blip_caption": cap,
            "chunk_doc_id": ch["doc_id"] if ch else None,
            "chunk_size_chars": ch["size_chars"] if ch else None,
            "gold_in_dialogue_text": gold_in_text,
            "gold_in_caption_only": gold_in_caption and not gold_in_text,
            "memory": ({"id": mem["id"], "memory_type": mem["memory_type"],
                        "status": mem["status"], "created_at": mem["created_at"],
                        "ts_valid_start": mem["ts_valid_start"],
                        "in_context": True, "dump_line": line,
                        "dump_file": "../dump/memories.live.jsonl"}
                       if mem else None),
        })
    an = ANALYSIS["locomo"][qid]
    # judges
    j = trace["judge"]
    verdicts = {
        "gemini-3.8-flash 3-vote (headline)": {
            "correct": j["gemini3vote"]["correct"],
            "votes": j["gemini3vote"]["votes"], "seeds": j["gemini3vote"]["seeds"],
            "reasons": [_clean(e) for e in j["gemini3vote"].get("explanations", [])],
        },
        "gpt-4o (second)": {"correct": j.get("gpt4o", {}).get("correct"),
                            "reason": _clean_one(j.get("gpt4o", {}))},
    }
    pt = trace.get("pipeline_trace", {})
    maint = "store frozen; all 23 memories active as-of answer (see README §5)"
    st, red = pipeline_status(an["label"], an["failed_op"], maint)
    rec = dict(
        question_id=qid, store="locomo", question_type=trace.get("category_name"),
        question=trace["question"], question_date=None,
        gold_answer=trace["gold_answer"], our_answer=trace["prediction"],
        verdicts=verdicts, source_turns=source,
        coverage=1.0,
        coverage_note="All 23 memories (<= top_k 30) are returned for every "
                      "question, so evidence coverage is 100% by construction.",
        answer_memory_in_context=any(s.get("memory") for s in source),
        answer_memory_rank="returned (1 of 23; whole conversation in context)",
        retrieval={"candidates": trace["retrieval"].get("candidates"),
                   "note": "whole conversation (23 memories) returned; "
                           "retrieval does no selection here."},
        reader_pipeline_trace=_reader(pt, None),
        asof_answer_memories=["all active (store frozen)"],
        pipeline_status={k: st[k] for k, _ in NODES}, pipeline_red=red,
        label=an["label"], failed_operation=an["failed_op"], why=an["why"],
        note=an.get("note", ""), my_observation="",
        links=_links_locomo(qid, run_dir),
    )
    return rec


def _keywords(gold):
    import re
    stop = {"the", "a", "an", "of", "on", "in", "to", "and", "or", "but",
            "with", "for", "at", "by", "that", "this", "is", "was", "were",
            "be", "been", "it", "not", "no", "some", "would", "since", "went",
            "before", "after", "about", "stating", "someone", "being", "able",
            "leave", "they", "she", "he"}
    return [w for w in re.findall(r"[a-z]+", gold.lower())
            if w not in stop and len(w) > 2]


def _clean(e):
    try:
        return json.loads(e).get("explanation") or json.loads(e).get("reasoning")
    except Exception:
        return e[:200]


def _clean_one(d):
    for e in (d.get("explanations") or []):
        return _clean(e)
    return d.get("reason") or d.get("explanation")


def _links_locomo(qid, run_dir):
    rel = lambda p: os.path.relpath(p, start=os.path.join(
        AUDIT, "memclaw_locomo", "questions"))
    return {
        "trace": rel(os.path.join(run_dir, "traces", f"{qid}.json")),
        "ingest_trace": rel(os.path.join(run_dir, "ingest_trace.json")),
        "failures_md": rel("experiments/results/locomo_caura_conv0/failures.md"),
        "question_groups": rel(os.path.join(run_dir, "question_groups")),
        "results": rel("experiments/results/locomo_caura_conv0/per_question.json"),
    }


# ------------------------------ markdown ----------------------------------

def md(rec):
    store = rec["store"]
    tables = {"row": "memory id(s)", "ss": "memories", "ctx": "reader context",
              "mnt": rec["pipeline_status"]["mnt"][1][:60]}
    L = [f"# {rec['question_id']} — {rec['question_type']} ({store})", ""]
    L.append(f"_Generated from `{rec['question_id']}.json` by "
             "`scripts/gen_question.py`._")
    L.append("")
    jf = _judges_failed(rec)
    L += ["## Summary", "",
          "| judge(s) failed | answer-mem rank | coverage | in context? | "
          "label | failed_operation |",
          "|---|---|---|---|---|---|",
          f"| {jf} | {rec.get('answer_memory_rank')} | "
          f"{_cov(rec)} | {'yes' if rec.get('answer_memory_in_context') else 'no'} | "
          f"**{rec['label']}** | {rec['failed_operation']} |", ""]

    L += ["## Pipeline for this question", "",
          "Marks: ✓ worked · ✗ failed · – not reached. Failed step(s) red. "
          "The maintenance node carries the answer-memory status **as of the "
          "answer window**.", "",
          mermaid(rec["pipeline_status"], rec["pipeline_red"], tables), ""]

    L += ["## This part didn't work", ""]
    for k, lbl in NODES:
        if rec["pipeline_status"][k][0] == "failed":
            L.append(f"- **{lbl} ✗** — {rec['pipeline_status'][k][1]}")
    L.append("")
    L.append("Working steps (evidence): add ✓ (memory stored), search ✓ "
             "(returned), context ✓ (in reader context) — except where marked "
             "✗ above.")
    L.append("")

    L += ["## Question", "",
          f"- **Asked:** {rec['question']}"]
    if rec.get("question_date"):
        L.append(f"- **Question date:** {rec['question_date']}")
    L += [f"- **Gold:** {rec['gold_answer']}",
          f"- **Our answer:** {rec['our_answer']}", "", "**Judge verdicts**", ""]
    for jk, jv in rec["verdicts"].items():
        if "votes" in jv:
            L.append(f"- `{jk}`: {'CORRECT' if jv['correct'] else 'WRONG'} "
                     f"(votes {jv['votes']}, seeds {jv['seeds']})")
            for i, r in enumerate(jv.get("reasons", [])):
                L.append(f"    - vote {i+1}: {r}")
        else:
            L.append(f"- `{jk}`: {'CORRECT' if jv.get('correct') else 'WRONG'} "
                     f"— {jv.get('reason')}")
    L.append("")

    L += ["## Source turns that hold the answer", ""]
    if store == "locomo":
        L.append(f"_{rec['coverage_note']}_")
        L.append("")
    for s in rec["source_turns"]:
        if store == "lme":
            L.append(f"- **{s.get('dataset_session_id')}** "
                     f"(session date {s.get('session_date')}), turn "
                     f"{s.get('turn_index_header')} ({s.get('role')}):")
            L.append(f"  > {(s.get('text') or '')[:400]}")
        else:
            L.append(f"- **{s['dia_id']}** ({s.get('speaker')}, "
                     f"{s.get('session')} — {s.get('session_date')}):")
            L.append(f"  > text: {(s.get('text') or '')[:300]}")
            if s.get("blip_caption"):
                flag = " ← gold is here, NOT in the dialogue text (caption " \
                       "never ingested)" if s.get("gold_in_caption_only") else ""
                L.append(f"  > image caption: {s['blip_caption']}{flag}")
    L.append("")

    L += ["## Memories built from those turns", "",
          "| id | type | ts_valid_start | status (as-of answer) | contains gold? | "
          "rank / in context | dump line |", "|---|---|---|---|---|---|---|"]
    for s in rec["source_turns"]:
        m = s.get("memory")
        if not m:
            L.append("| — | — | — | — | NOT STORED | — | — |")
            continue
        if store == "lme":
            asof = (m.get("asof") or {}).get("as_of", "—")
            cg = "yes" if m.get("contains_gold") else "no"
            rk = f"{m['rank']} ({m['retrieval_kind']}); in ctx " \
                 f"{'yes' if m['in_context'] else 'no'}"
            L.append(f"| `{m['id'][:8]}…` | {m['memory_type']} | "
                     f"{m['ts_valid_start']} | {asof} | {cg} | {rk} | "
                     f"`{m['dump_file']}`:{m['dump_line']} |")
        else:
            cg = "caption-only (NOT stored)" if s.get("gold_in_caption_only") \
                 else ("yes" if s.get("gold_in_dialogue_text") else "see text")
            L.append(f"| `{m['id'][:8]}…` | {m['memory_type']} | "
                     f"{m['ts_valid_start']} | active (frozen) | {cg} | "
                     f"returned, in ctx yes | "
                     f"`{m['dump_file']}`:{m['dump_line']} |")
    L.append("")

    if store == "lme":
        L += ["## Top 10 retrieved (★ = answer memory)", "",
              "| pos | score | type | title |", "|---|---|---|---|"]
        for r in rec["retrieval"]["full_list"][:10]:
            sc = f"{r['score']:.4f}" if r["score"] is not None else "— (sibling)"
            star = "★ " if r["is_answer_memory"] else ""
            L.append(f"| {r['pos']} | {sc} | {r['memory_type']} | "
                     f"{star}{(r['title'] or '')[:55]} |")
        L.append("")
        L.append(f"_{rec['retrieval']['note']} Full "
                 f"{rec['retrieval']['retrieved_count']}-item list "
                 f"({rec['retrieval']['scored_seeds']} scored seeds) in the JSON._")
        L.append("")

    pt = rec["reader_pipeline_trace"]
    L += ["## What the reader was given (agentic-v1 stages)", "",
          f"- **extract** → {pt.get('facts')}",
          f"- **answer** (initial) → {pt.get('initial_answer')}",
          f"- **infer** → {pt.get('inference_answer')}",
          f"- **verify** → {pt.get('verifier_reason')}",
          f"- evidence_status=`{pt.get('evidence_status')}`, "
          f"support_status=`{pt.get('support_status')}`", ""]

    L += ["## Why (2 sentences)", "", rec["why"], ""]
    if rec.get("note"):
        L += [f"**Note:** {rec['note']}", ""]
    L += ["## My observation", "", rec["my_observation"] or "_(empty)_", "",
          "## Links", ""]
    for k, v in rec["links"].items():
        L.append(f"- {k}: [`{v}`]({v})")
    L.append(f"- this record: [`{rec['question_id']}.json`]"
             f"({rec['question_id']}.json)")
    L.append("")
    return "\n".join(L)


def _judges_failed(rec):
    out = []
    for jk, jv in rec["verdicts"].items():
        if not jv.get("correct"):
            out.append(jk)
    return ", ".join(out) or "—"


def _cov(rec):
    c = rec.get("coverage")
    if c is None:
        return "—"
    return "100%" if c == 1 else f"{c*100:.0f}%"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("store", choices=["lme", "locomo"])
    ap.add_argument("qid")
    ap.add_argument("--run", required=True)
    a = ap.parse_args()
    if a.store == "lme":
        rec = build_lme(a.qid, a.run)
        outdir = os.path.join(AUDIT, "memclaw_lme", "questions")
    else:
        rec = build_locomo(a.qid, a.run)
        outdir = os.path.join(AUDIT, "memclaw_locomo", "questions")
    os.makedirs(outdir, exist_ok=True)
    json.dump(rec, open(os.path.join(outdir, f"{a.qid}.json"), "w"), indent=1)
    open(os.path.join(outdir, f"{a.qid}.md"), "w").write(md(rec))
    print("wrote", a.qid, rec["label"], "|", rec["failed_operation"][:40])


if __name__ == "__main__":
    main()
