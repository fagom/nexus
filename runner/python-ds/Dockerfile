# Sandbox image for hands-on labs: Python with the data and AI libraries already installed,
# because lab containers run with no network. Built by `./nexus runtimes`.
FROM python:3.13-slim
COPY requirements.txt /opt/requirements.txt
RUN pip install --no-cache-dir -r /opt/requirements.txt
# In-sandbox helpers that labs import (model, tracing, plots).
COPY nexus_lab.py /usr/local/lib/python3.13/site-packages/nexus_lab.py
# Fonts are cached once here; containers have a read-only root at run time.
ENV MPLBACKEND=Agg PYTHONDONTWRITEBYTECODE=1
RUN python -c "import matplotlib.pyplot" && python -m compileall -q /usr/local/lib/python3.13/site-packages > /dev/null || true
