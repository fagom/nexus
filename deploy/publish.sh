#!/usr/bin/env bash
# On the server, once your account exists and the DNS record points here: put the site behind nginx with HTTPS.
#   NEXUS_DOMAIN=learn.example.com bash /opt/nexus/deploy/publish.sh
set -euo pipefail
: "${NEXUS_DOMAIN:?set NEXUS_DOMAIN to the host name of the site}"

# The first visitor creates the only account, so never publish before it exists.
curl -sf http://127.0.0.1:8200/api/auth/status | grep -q '"needs_setup":false' ||
  { echo "Create your account first, over an SSH tunnel (see deploy/README.md)."; exit 1; }
getent ahostsv4 "$NEXUS_DOMAIN" >/dev/null || { echo "$NEXUS_DOMAIN has no DNS record yet."; exit 1; }

# Only written once: certbot edits this file, and re-copying it would remove HTTPS.
SITE=/etc/nginx/sites-available/$NEXUS_DOMAIN
[ -f "$SITE" ] || sed "s/__DOMAIN__/$NEXUS_DOMAIN/" /opt/nexus/deploy/nginx.conf | sudo tee "$SITE" >/dev/null
sudo ln -sf "$SITE" "/etc/nginx/sites-enabled/$NEXUS_DOMAIN"
sudo nginx -t -q && sudo systemctl reload nginx
sudo certbot --nginx -d "$NEXUS_DOMAIN" --redirect --non-interactive
