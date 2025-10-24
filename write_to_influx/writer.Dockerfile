FROM python:3.10-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY write_to_influxdb.py .

CMD ["python", "write_to_influxdb.py"]
