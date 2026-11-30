# syntax=docker/dockerfile:1
FROM python:3.11-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Copy dependency specifications
COPY requirements.txt ./

# Install Python runtime dependencies and Gunicorn
RUN pip install --no-cache-dir -r requirements.txt gunicorn

# Copy application source code
COPY . /app

# Environment variables
ENV PORT=5000 \
    FLASK_DEBUG=0 \
    PYTHONUNBUFFERED=1

EXPOSE 5000

# Container healthcheck
HEALTHCHECK --interval=30s --timeout=5s --start-period=5s --retries=3 \
  CMD curl -f http://localhost:5000/health || exit 1

# Start production server with Gunicorn
CMD ["gunicorn", "-w", "4", "-b", "0.0.0.0:5000", "app:app"]
