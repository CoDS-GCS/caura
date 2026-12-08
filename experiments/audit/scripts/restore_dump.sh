#!/usr/bin/env bash
# Restore the LongMemEval after-ingestion dump into a THROWAWAY database
# (`caura_dump_audit`) inside the live Postgres container, for dump-vs-live
# comparison. NEVER restores into the live `caura` database.
#
# Read-only w.r.t. the live store. Safe to re-run (drops + recreates the temp
# db). The dump is VM-only (~325 MB, git-ignored).
set -euo pipefail

CONTAINER=caura-db-1
TEMP_DB=caura_dump_audit
DUMP=experiments/runs/lme_caura_default_60q_INVALID_retrieval0/memory_dump.sql.gz

if [[ ! -f "$DUMP" ]]; then
  echo "dump not found: $DUMP (VM-only, >50MB, git-ignored)" >&2
  exit 1
fi

echo "md5: $(md5sum "$DUMP" | cut -d' ' -f1)"
docker exec "$CONTAINER" psql -U caura -d postgres \
  -c "DROP DATABASE IF EXISTS $TEMP_DB;"
docker exec "$CONTAINER" psql -U caura -d postgres \
  -c "CREATE DATABASE $TEMP_DB;"
zcat "$DUMP" | docker exec -i "$CONTAINER" \
  psql -U caura -d "$TEMP_DB" -v ON_ERROR_STOP=0 >/tmp/restore_dump.log 2>&1
echo "restore errors: $(grep -c ERROR /tmp/restore_dump.log || true)"
docker exec "$CONTAINER" psql -U caura -d "$TEMP_DB" \
  -c "SELECT count(*) AS memories FROM memories;"
echo "done -> $TEMP_DB"
