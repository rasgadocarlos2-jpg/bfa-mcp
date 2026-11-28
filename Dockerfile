FROM python:3.12-slim

WORKDIR /app

# System deps (minimal)
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    && rm -rf /var/lib/apt/lists/*

# Install Python deps first (better layer caching)
COPY pyproject.toml requirements.txt ./
RUN pip install --no-cache-dir -e .

# Copy source
COPY server.py bfa_client.py storage.py products.py validation.py ./
COPY LICENSE README.md ./

# State directory (mount a volume here to persist)
RUN mkdir -p /root/.bfa-mcp && chmod 700 /root/.bfa-mcp

# Non-root user for prod (commented for stdio compatibility with Claude Desktop)
# RUN useradd -m -u 1000 mcp && chown -R mcp:mcp /app /root/.bfa-mcp
# USER mcp

ENV BFA_MODE=mock
ENV PYTHONUNBUFFERED=1
ENV PYTHONIOENCODING=utf-8

ENTRYPOINT ["python", "server.py"]
