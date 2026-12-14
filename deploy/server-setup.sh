#!/usr/bin/env bash
# One-time setup on an Ubuntu server with Docker, nginx, certbot and uv (run with sudo rights). Safe to re-run.
#   bash /opt/nexus/deploy/server-setup.sh
set -euo pipefail
SRC=/opt/nexus/deploy
ENV=/etc/nexus/nexus.env

id nexus >/dev/null 2>&1 || sudo useradd --system --home /var/lib/nexus --shell /usr/sbin/nologin nexus
sudo install -d -o nexus -g nexus -m 750 /var/lib/nexus
sudo install -d -o root -g nexus -m 750 /etc/nexus
sudo test -f $ENV || sudo install -o root -g nexus -m 640 /dev/null $ENV

# Its own Postgres on localhost only, with generated secrets that never leave the server.
add() { sudo grep -q "^$1=" $ENV || echo "$1=$2" | sudo tee -a $ENV >/dev/null; }
add NEXUS_DATABASE_URL "postgresql+psycopg://nexus:$(openssl rand -hex 24)@127.0.0.1:5434/nexus"
add NEXUS_AUTH_SECRET "$(openssl rand -hex 32)"
add NEXUS_RUNNER_CONCURRENCY 2
PW=$(sudo grep '^NEXUS_DATABASE_URL=' $ENV | sed -E 's#.*//nexus:([^@]+)@.*#\1#')
if ! sudo docker inspect nexus-pg >/dev/null 2>&1; then
  sudo docker run -d --name nexus-pg --restart unless-stopped \
    -p 127.0.0.1:5434:5432 -v nexus-pg-data:/var/lib/postgresql/data \
    -e POSTGRES_USER=nexus -e POSTGRES_PASSWORD="$PW" -e POSTGRES_DB=nexus \
    --memory 384m --log-opt max-size=10m --log-opt max-file=3 \
    postgres:17-alpine -c shared_buffers=64MB -c max_connections=40 >/dev/null
fi
for _ in $(seq 60); do sudo docker exec nexus-pg pg_isready -q -h 127.0.0.1 -U nexus -d nexus && break; sleep 1; done

sudo install -m 644 $SRC/nexus.service /etc/systemd/system/nexus.service
# The snap package of Docker cannot run the sandboxes, so give them their own daemon (needs apt's docker.io).
if sudo docker info --format '{{.DockerRootDir}}' | grep -q '^/var/snap/'; then
  [ -x /usr/bin/dockerd ] || { echo "Install docker.io first: the snap Docker cannot run the sandboxes."; exit 1; }
  echo '{}' | sudo tee /etc/nexus/docker.json >/dev/null
  sudo install -m 644 $SRC/nexus-docker.service /etc/systemd/system/nexus-docker.service
  sudo install -D -m 644 $SRC/nexus-docker.conf /etc/systemd/system/nexus.service.d/sandbox-docker.conf
  sudo systemctl daemon-reload
  sudo systemctl enable -q --now nexus-docker
fi
sudo systemctl daemon-reload
sudo systemctl enable nexus >/dev/null 2>&1

echo "server setup ok"
