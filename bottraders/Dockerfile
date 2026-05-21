FROM python:3.12-slim

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    curl \
    && rm -rf /var/lib/apt/lists/*

COPY pyproject.toml .
COPY bottraders ./bottraders
RUN pip install --no-cache-dir -e .

ENV PYTHONPATH=/app:/workspace/apps/api

CMD ["bottraders", "run"]
