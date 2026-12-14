#!/usr/bin/env bash
# Ship the current checkout to the server.
#   NEXUS_HOST=ubuntu@server NEXUS_SSH_KEY=path/to/key.pem deploy/deploy.sh [--sync-only]
# First time: run with --sync-only, then server-setup.sh, release.sh and runtimes.sh on the server
# (see deploy/README.md). Later releases: run without flags.
set -euo pipefail
cd "$(dirname "$0")/.."
: "${NEXUS_HOST:?set NEXUS_HOST, for example ubuntu@server}"
SSH="ssh ${NEXUS_SSH_KEY:+-i $NEXUS_SSH_KEY} -o ConnectTimeout=15"

echo "> building web"
(cd apps/web && pnpm install --frozen-lockfile --silent && pnpm build >/dev/null)

echo "> syncing code"
$SSH "$NEXUS_HOST" 'sudo install -d -o "$USER" -g "$USER" -m 755 /opt/nexus'
rsync -az --delete -e "$SSH" \
  --exclude '.git' --exclude 'node_modules' --exclude '.venv' --exclude '.python' --exclude '.env' \
  --exclude '.nexus' --exclude '__pycache__' --exclude '.pytest_cache' --exclude '*.dump' --exclude '.DS_Store' \
  --exclude 'supabase/.temp' --exclude 'supabase/.branches' --exclude '/logs' --exclude '/docs' \
  --exclude '/apps/web/src' \
  ./ "$NEXUS_HOST:/opt/nexus/"

[ "${1:-}" = "--sync-only" ] && { echo "> synced"; exit 0; }
echo "> releasing"
$SSH "$NEXUS_HOST" 'bash /opt/nexus/deploy/release.sh'
