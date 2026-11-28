FROM python:3.11-slim AS base

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app

WORKDIR /app
COPY backend/requirements-demo.txt /app/backend/requirements-demo.txt
RUN pip install --no-cache-dir -r /app/backend/requirements-demo.txt

FROM base AS research
COPY backend/requirements.txt /app/backend/requirements.txt
RUN pip install --no-cache-dir --index-url https://download.pytorch.org/whl/cpu \
    torch==2.4.0 torchvision==0.19.0 torchaudio==2.4.0 \
    && pip install --no-cache-dir -r /app/backend/requirements.txt
COPY ai /app/ai
COPY backend /app/backend
WORKDIR /app/backend
EXPOSE 8000
CMD ["python", "-m", "app.serve"]

FROM base AS demo
COPY ai /app/ai
COPY backend /app/backend
WORKDIR /app/backend
EXPOSE 8000
CMD ["python", "-m", "app.serve"]
