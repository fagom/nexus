#!/usr/bin/env bash
# On the server: download and build the code sandboxes. Heavy: avoid busy hours.
set -euo pipefail
cd /opt/nexus/services/api
sudo env PYTHONDONTWRITEBYTECODE=1 nice -n 10 .venv/bin/python -m nexus.cli runtimes

# With a separate sandbox daemon (which has no network to build with), build above and then copy across.
SANDBOX=unix:///run/nexus-docker.sock
if [ -S /run/nexus-docker.sock ]; then
  mapfile -t images < <(sudo .venv/bin/python -c 'from nexus.runner import languages; print(*sorted({l.image for l in languages().values()}), sep="\n")')
  sudo docker save "${images[@]}" | sudo docker -H $SANDBOX load -q
  # Only our own builds: base images may be in use by something else on the server.
  for i in "${images[@]}"; do [[ $i != nexus-* ]] || sudo docker rmi "$i" >/dev/null 2>&1 || true; done
  sudo env PYTHONDONTWRITEBYTECODE=1 DOCKER_HOST=$SANDBOX .venv/bin/python -m nexus.cli runtimes --check
else
  sudo env PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -m nexus.cli runtimes --check
fi
