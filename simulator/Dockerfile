FROM python:3.11-slim

RUN apt-get update && apt-get install -y \
    mosquitto-clients iputils-ping \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY simulator.py .

RUN pip install paho-mqtt

#CMD ["python3", "simulator.py"]
CMD ["python3", "-u", "simulator.py"]

