#!/usr/bin/env bash
# On the server: apply supabase/migrations/*.sql that have not run yet, in order, each in a transaction.
set -euo pipefail
PSQL="sudo docker exec -i nexus-pg psql -U nexus -d nexus -q -v ON_ERROR_STOP=1"
$PSQL -c "set client_min_messages = warning; create table if not exists nexus_migrations (name text primary key, applied_at timestamptz not null default now())"
for f in /opt/nexus/supabase/migrations/*.sql; do
  n=$(basename "$f")
  if [ -z "$($PSQL -At -c "select 1 from nexus_migrations where name = '$n'")" ]; then
    { cat "$f"; echo; echo "insert into nexus_migrations (name) values ('$n');"; } | $PSQL --single-transaction
    echo "applied $n"
  fi
done
