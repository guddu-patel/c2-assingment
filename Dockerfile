# Secure Knowledge Assistant (Python): API + MCP server + demo UI.
FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1 HF_HOME=/opt/hf-cache TOKENIZERS_PARALLELISM=false
WORKDIR /app

# CPU-only PyTorch first (the default Linux wheel is a multi-GB CUDA build we do not need).
RUN pip install torch --index-url https://download.pytorch.org/whl/cpu
COPY requirements.txt .
RUN pip install -r requirements.txt

# Download the two free models at build time so the container starts without internet.
RUN python -c "from sentence_transformers import CrossEncoder, SentenceTransformer; \
SentenceTransformer('sentence-transformers/all-MiniLM-L6-v2'); CrossEncoder('cross-encoder/ms-marco-MiniLM-L-6-v2')"

COPY *.py ./
COPY static ./static
COPY config ./config
COPY data ./data

# Never run as root; the audit log is written to /app/logs (mount a volume to keep it).
RUN useradd --create-home app && mkdir -p /app/logs && chown -R app /app/logs
USER app
ENV HF_HUB_OFFLINE=1
EXPOSE 8000

# /health needs no key and reveals nothing.
HEALTHCHECK --interval=30s --timeout=5s --start-period=90s --retries=3 \
  CMD python -c "import urllib.request,sys; sys.exit(0 if urllib.request.urlopen('http://127.0.0.1:8000/health').status==200 else 1)"

CMD ["uvicorn", "app:create_app", "--factory", "--host", "0.0.0.0", "--port", "8000"]
