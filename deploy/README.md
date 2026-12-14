# Running Nexus on a server

For one person, on an Ubuntu server that already has Docker, nginx, certbot and uv. About 8 GB of memory
is comfortable if the server does other work too.

**Read this first.** Code labs run in Docker, so the `nexus` service user can control a Docker daemon,
which is equivalent to root. If the server's Docker is the snap package, the sandboxes get their own
daemon (`nexus-docker`, from apt's `docker.io`), because the snap one cannot run them. Do not put Nexus beside data you could not afford to expose unless you accept
that risk. Allow only SSH and HTTPS in the server's firewall.

## First install

```sh
export NEXUS_HOST=ubuntu@<server> NEXUS_SSH_KEY=<key.pem>
deploy/deploy.sh --sync-only
ssh -i $NEXUS_SSH_KEY $NEXUS_HOST 'bash /opt/nexus/deploy/server-setup.sh'
ssh -i $NEXUS_SSH_KEY $NEXUS_HOST 'bash /opt/nexus/deploy/release.sh'
ssh -i $NEXUS_SSH_KEY $NEXUS_HOST 'bash /opt/nexus/deploy/runtimes.sh'
```

Create your account before the site is public, because the first visitor becomes the administrator. Keep
this tunnel open and use http://127.0.0.1:8200:

```sh
ssh -i $NEXUS_SSH_KEY -L 8200:127.0.0.1:8200 $NEXUS_HOST
```

Then, once the domain's A record points at the server:

```sh
ssh -i $NEXUS_SSH_KEY $NEXUS_HOST 'NEXUS_DOMAIN=<domain> bash /opt/nexus/deploy/publish.sh'
```

For AI mock interviews, add `ANTHROPIC_API_KEY=` or `OPENAI_API_KEY=` to `/etc/nexus/nexus.env` on the
server and run `sudo systemctl restart nexus`.

## Every release

```sh
git checkout vX.Y.Z
deploy/deploy.sh
```

Run `runtimes.sh` again when the changelog mentions sandbox images.

## Backup

```sh
ssh -i $NEXUS_SSH_KEY $NEXUS_HOST 'sudo docker exec nexus-pg pg_dump -U nexus -d nexus -Fc' > nexus.dump
```
