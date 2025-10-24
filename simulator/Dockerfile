FROM python:3.11-slim

RUN apt-get update && apt-get install -y \
    mosquitto-clients iputils-ping \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY simulator.py .
COPY config/config_local_test.json .

# Install Python dependencies
RUN pip install --no-cache-dir \
    paho-mqtt \
    psycopg2-binary

CMD ["python3", "-u", "simulator.py"]
