#!/usr/bin/env bash
# On the server: download and build the code sandboxes. Heavy: avoid busy hours.
set -euo pipefail
cd /opt/nexus/services/api
sudo env PYTHONDONTWRITEBYTECODE=1 nice -n 10 .venv/bin/python -m nexus.cli runtimes
sudo env PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -m nexus.cli runtimes --check
