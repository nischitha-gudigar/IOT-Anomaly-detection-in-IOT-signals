FROM python:3.11-slim

WORKDIR /app
COPY . /app

# Install PostgreSQL client
RUN apt-get update && apt-get install -y --no-install-recommends \
    postgresql-client \
 && rm -rf /var/lib/apt/lists/*

# Install Python dependencies
RUN pip install --no-cache-dir psycopg2-binary

# Environment variables (can also be set in docker-compose)
ENV DB_HOST=postgres
ENV DB_PORT=5432
ENV DB_USER=p10user
ENV DB_PASSWORD=p10user
ENV DB_NAME=P10IoTSolutions

# Entry point: wait for Postgres, apply schema, run Python script
ENTRYPOINT ["sh", "-c", "\
  echo 'Waiting for Postgres...'; \
  until pg_isready -h $DB_HOST -U $DB_USER -d $DB_NAME; do sleep 2; done; \
  echo 'Postgres ready, applying schema...'; \
  export PGPASSWORD=$DB_PASSWORD; \
  if [ -f /app/init_schema.sql ]; then \
      psql -h $DB_HOST -U $DB_USER -d $DB_NAME -f /app/init_schema.sql; \
  else \
      echo 'init_schema.sql not found!'; exit 1; \
  fi; \
  echo 'Running hierarchy init script...'; \
  python3 /app/init_hierarchy.py; \
"]
