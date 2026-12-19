# Sandbox image for hands-on labs: Python with the data and AI libraries already installed,
# because lab containers run with no network. Built by `./nexus runtimes`.
FROM python:3.13-slim
COPY requirements.txt /opt/requirements.txt
RUN pip install --no-cache-dir -r /opt/requirements.txt
# git for the version control labs. After pip, so the big layer above stays cached.
RUN apt-get update -qq && apt-get install -y -qq --no-install-recommends git >/dev/null && rm -rf /var/lib/apt/lists/*
# Neovim, pinned, for the editor labs (headless: no UI, no network). The release tarball is picked by CPU.
ARG NVIM_VERSION=v0.10.4
RUN set -eu; arch="$(uname -m)"; case "$arch" in aarch64) a=arm64 ;; *) a=x86_64 ;; esac; \
    python -c "import urllib.request as u; u.urlretrieve('https://github.com/neovim/neovim/releases/download/${NVIM_VERSION}/nvim-linux-${a}.tar.gz', '/tmp/nvim.tgz')"; \
    mkdir -p /opt/nvim && tar -xzf /tmp/nvim.tgz -C /opt/nvim --strip-components=1 && rm /tmp/nvim.tgz && \
    ln -s /opt/nvim/bin/nvim /usr/local/bin/nvim && nvim --version | head -1
# The RPC client the Neovim labs drive the editor with. Last, so changing it keeps the layers above.
RUN pip install --no-cache-dir pynvim==0.5.2
# In-sandbox helpers that labs import (model, tracing, plots).
COPY nexus_lab.py /usr/local/lib/python3.13/site-packages/nexus_lab.py
# Fonts are cached once here; containers have a read-only root at run time.
ENV MPLBACKEND=Agg PYTHONDONTWRITEBYTECODE=1
RUN python -c "import matplotlib.pyplot" && python -m compileall -q /usr/local/lib/python3.13/site-packages > /dev/null || true
