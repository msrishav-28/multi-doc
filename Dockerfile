FROM node:22-slim AS web-build

WORKDIR /web
COPY web/package*.json ./
RUN npm ci
COPY web/ ./
RUN npm run build

FROM python:3.11-slim

ENV PYTHONUNBUFFERED=1 \
    MULTIDOC_DATABASE_URL=sqlite:////data/multidoc.db \
    MULTIDOC_STORAGE_DIR=/data/storage

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    libglib2.0-0 \
    libgl1 \
    && rm -rf /var/lib/apt/lists/*

COPY pyproject.toml README.md ./
COPY multidoc/ ./multidoc/
COPY main.py ./main.py
COPY --from=web-build /web/dist ./web/dist

RUN pip install --no-cache-dir .

EXPOSE 8000
VOLUME ["/data"]

HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/api/health', timeout=3).read()"

CMD ["multidoc", "serve", "--host", "0.0.0.0", "--port", "8000"]
