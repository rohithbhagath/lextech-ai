# Use official light Python image
FROM python:3.11-slim as base

# Prevent Python from writing .pyc files and enable unbuffered logging
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

WORKDIR /workspace/backend

# Install system dependencies needed for compiling certs, building tools
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    libpq-dev \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Copy dependencies first for efficient caching
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy the rest of the application
COPY . .

# Create a non-root user for security compliance in production
RUN useradd -u 10011 -m appuser && chown -R appuser:appuser /workspace

USER appuser

# Expose FastAPI port
EXPOSE 8000

# Set PYTHONPATH so that backend.X imports resolve correctly
ENV PYTHONPATH=/workspace

# Start Uvicorn production server
CMD ["uvicorn", "backend.app.main:app", "--host", "0.0.0.0", "--port", "8000"]
