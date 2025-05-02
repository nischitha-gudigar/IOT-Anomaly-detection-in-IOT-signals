FROM python:3.10-slim
WORKDIR /app
COPY backend.py .
RUN pip install paho-mqtt mysql-connector-python
#CMD ["python3", "backend.py"]
CMD ["python3", "-u", "backend.py"]