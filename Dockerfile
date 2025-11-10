# ASPIS-MoE Docker Image
# Runs the HTTP sidecar server

FROM python:3.11-slim

WORKDIR /app

# Copy Python package
COPY python/aspis_moe ./aspis_moe
COPY python/requirements.txt .

# Install dependencies
RUN pip install --no-cache-dir -r requirements.txt

# Copy default configurations
COPY config /config

# Expose sidecar port
EXPOSE 8080

# Health check
HEALTHCHECK --interval=30s --timeout=3s --start-period=5s --retries=3 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8080/health')"

# Run sidecar
ENV PYTHONPATH=/app
CMD ["python", "-m", "aspis_moe.sidecar", "--config", "/config/basic_gate.yaml", "--port", "8080"]
