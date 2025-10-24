# Use official Python slim image
FROM python:3.10-slim

# Set working directory
WORKDIR /app

# Install required system packages
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    build-essential \
    libpq-dev \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements file
COPY requirements.txt .

# Install Python dependencies
RUN pip install --no-cache-dir --upgrade pip \
    && pip install --no-cache-dir -r requirements.txt

# Install psycopg2-binary explicitly (fixes ModuleNotFoundError)
RUN pip install --no-cache-dir psycopg2-binary

# Copy all project files
COPY . .

# Expose MQTT port (optional)
EXPOSE 1883

# Default command
CMD ["python", "detect_anomalies_real.py"]
