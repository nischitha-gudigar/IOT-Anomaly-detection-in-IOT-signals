# Dockerfile for InfluxDB 2.x server
FROM influxdb:2.7

# No additional steps needed; all configuration is handled via environment variables in docker-compose.yml
# This container will run the InfluxDB server only.
