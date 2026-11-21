FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    HF_HOME=/app/.cache/huggingface \
    PORT=8000

WORKDIR /app

# Install CPU-only PyTorch first to avoid multi-GB CUDA wheels on CPU API hosts.
RUN pip install --upgrade pip && \
    pip install --index-url https://download.pytorch.org/whl/cpu torch && \
    pip install --no-cache-dir \
      "fastapi>=0.115,<1" \
      "uvicorn>=0.30,<1" \
      "sentence-transformers>=3,<6" \
      "numpy>=1.26,<3"

COPY engine.py api.py ./
COPY artifacts ./artifacts

RUN useradd --create-home --shell /usr/sbin/nologin appuser && \
    mkdir -p /app/.cache/huggingface && \
    chown -R appuser:appuser /app

USER appuser

EXPOSE 8000

CMD ["sh", "-c", "uvicorn api:app --host 0.0.0.0 --port ${PORT:-8000} --workers 1"]
