FROM python:3.10-slim

WORKDIR /app

COPY data_cleaning.py ./
COPY requirements.txt ./

RUN pip install --no-cache-dir -r requirements.txt

CMD ["python3", "data_cleaning.py"]
