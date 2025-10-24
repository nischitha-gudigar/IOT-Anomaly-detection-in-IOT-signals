FROM python:3.10-slim

WORKDIR /app


# Copy all necessary scripts and config
COPY . ./

RUN pip install --no-cache-dir -r requirements.txt && pip install --no-cache-dir apscheduler

CMD ["python3", "run_scheduled_tasks.py"]
