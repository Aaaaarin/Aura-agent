FROM python:3.11-slim

WORKDIR /app

# System dependencies for opencv-python-headless (if needed by any import path)
RUN apt-get update && \
    apt-get install -y --no-install-recommends \
    libgl1 \
    libglib2.0-0 \
    libsm6 \
    libxrender1 \
    libxext6 \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# Ensure frontend/static exists (even if empty) so FastAPI StaticFiles mount works
RUN mkdir -p frontend/static

# Cloud Run injects PORT env var (default 8080)
ENV PORT=8080

EXPOSE 8080

# WebSocket-safe uvicorn config:
#   --ws-ping-interval 60  : send WS ping every 60s (default 20s too aggressive for Cloud Run)
#   --ws-ping-timeout 60   : allow 60s for pong response
#   --timeout-keep-alive 65 : HTTP keep-alive slightly above ping interval
CMD ["sh", "-c", "uvicorn backend.main:app --host 0.0.0.0 --port $PORT --ws-ping-interval 60 --ws-ping-timeout 60 --timeout-keep-alive 65"]
