#!/usr/bin/env bash
# On the server: install dependencies, migrate, load content, restart. Run by deploy.sh.
set -euo pipefail
cd /opt/nexus/services/api
UV=$(command -v uv || echo /snap/bin/uv)
UV_PYTHON_INSTALL_DIR=/opt/nexus/.python UV_PYTHON_PREFERENCE=only-managed $UV sync --frozen --no-dev --python 3.13 -q
bash /opt/nexus/deploy/migrate.sh
sudo -u nexus bash -c 'set -a; . /etc/nexus/nexus.env; set +a; cd /opt/nexus/services/api && PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -m nexus.cli seed'
sudo systemctl restart nexus
for _ in $(seq 60); do curl -sf -o /dev/null http://127.0.0.1:8200/api/health && break; sleep 1; done
curl -s -o /dev/null -w "health %{http_code}\n" http://127.0.0.1:8200/api/health
