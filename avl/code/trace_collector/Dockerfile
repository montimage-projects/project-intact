FROM python:3.12-slim

LABEL org.opencontainers.image.source="https://github.com/montimage-projects/project-intact"
LABEL org.opencontainers.image.description="INTACT AVL CAN and power trace collection and preprocessing adapter"
LABEL org.opencontainers.image.version="0.1.0"

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

RUN apt-get update \
    && apt-get install -y --no-install-recommends curl \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .

RUN pip install --no-cache-dir -r requirements.txt

COPY app/ ./app/

RUN mkdir -p /data/raw /data/processed

CMD ["python", "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", "8002"]