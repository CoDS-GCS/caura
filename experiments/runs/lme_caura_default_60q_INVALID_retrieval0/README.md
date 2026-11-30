# lme_caura_default_60q — INVALID (retrieval returned 0)

This run **built the valid memory store** for the 60-question LongMemEval subset (all 60 ingested; 52,921 memories). Its **answers are invalid**: DB crashes made `/search` fail, and the upstream harness silently turned those errors into empty retrievals, so **18/60** questions were answered on zero context. The accuracy numbers from this run must not be used.

**The valid results are in [`../lme_caura_default_60q_answer2/`](../lme_caura_default_60q_answer2/)** — an answer-only rerun (`--reuse-store`) on this run's frozen store, which scores **53/60**.

The large artifacts are **on the VM only** (git-ignored, >50 MB):

- memory dump: `/shared_mnt/loubna/caura/experiments/runs/lme_caura_default_60q_INVALID_retrieval0/memory_dump.sql.gz` (~325 MB)
- per-memory export: `/shared_mnt/loubna/caura/experiments/runs/lme_caura_default_60q_INVALID_retrieval0/memories.jsonl` (~88 MB)
- container logs: `/shared_mnt/loubna/caura/experiments/runs/lme_caura_default_60q_INVALID_retrieval0/caura_logs.txt` (~564 MB)
