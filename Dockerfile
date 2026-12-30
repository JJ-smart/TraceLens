FROM node:24-bookworm-slim AS frontend
WORKDIR /build/frontend
COPY frontend/package*.json ./
RUN npm ci --no-fund --no-audit
COPY frontend/ ./
COPY benchmark/selection.json benchmark/results.json benchmark/hybrid.json benchmark/adaptive.json /build/benchmark/
COPY benchmark/real/results.json benchmark/real/windows.json /build/benchmark/real/
COPY benchmark/semantic/results.json /build/benchmark/semantic/
RUN npm run typecheck && npm run build

FROM python:3.11-slim-bookworm
RUN apt-get update && apt-get install -y --no-install-recommends git ca-certificates && rm -rf /var/lib/apt/lists/*
WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
COPY requirements.txt .
RUN python -m pip install --no-cache-dir --disable-pip-version-check -r requirements.txt && mkdir -p /app/local && chown 10001:10001 /app/local
COPY api.py repo_graph.py compare.py tracelens_sdk.py semantic_adapter.py shipping-tree.json README.md index.html ./
COPY evidence/results.json evidence/
COPY benchmark/__init__.py benchmark/
COPY benchmark/semantic/__init__.py benchmark/semantic/scoring.py benchmark/semantic/
COPY --from=frontend /build/runs.html ./
USER 10001:10001
EXPOSE 18084
HEALTHCHECK --interval=5s --timeout=4s --start-period=10s --retries=8 CMD ["python","-c","from urllib.request import urlopen; urlopen('http://127.0.0.1:18084/healthz', timeout=3).close()"]
CMD ["python","-m","uvicorn","api:app","--host","0.0.0.0","--port","18084"]

