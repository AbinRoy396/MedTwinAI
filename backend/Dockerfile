FROM python:3.11-slim AS base

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app

WORKDIR /app
COPY backend/requirements-demo.txt /app/backend/requirements-demo.txt
RUN pip install --no-cache-dir -r /app/backend/requirements-demo.txt
RUN groupadd --gid 10001 medtwin && useradd --uid 10001 --gid medtwin --no-create-home medtwin \
    && install -d -o medtwin -g medtwin -m 0700 /var/lib/medtwinai
COPY digital_twin /app/digital_twin
# Cross-check the frontend evidence register against the archived audit in CI.
COPY frontend/app/research-inventory.json /app/frontend/app/research-inventory.json

FROM base AS demo
COPY ai /app/ai
COPY backend /app/backend
# v1.1 regression tests import the synthetic scenario oracle from scripts.
COPY scripts /app/scripts
WORKDIR /app/backend
USER 10001:10001
EXPOSE 8000
CMD ["python", "-m", "app.serve"]

FROM demo AS ci
USER root
RUN pip install --no-cache-dir coverage==7.10.7
USER 10001:10001

FROM base AS research
COPY backend/requirements.txt /app/backend/requirements.txt
RUN pip install --no-cache-dir --index-url https://download.pytorch.org/whl/cpu \
    torch==2.4.0 torchvision==0.19.0 torchaudio==2.4.0 \
    && pip install --no-cache-dir -r /app/backend/requirements.txt
COPY ai /app/ai
COPY backend /app/backend
# v1.1 regression tests import the synthetic scenario oracle from scripts.
COPY scripts /app/scripts
WORKDIR /app/backend
USER 10001:10001
EXPOSE 8000
CMD ["python", "-m", "app.serve"]
