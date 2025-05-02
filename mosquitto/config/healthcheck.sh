#!/bin/sh
# Wait to ensure Mosquitto is up
sleep 5

# Subscribe and wait for message (background)
timeout 10 mosquitto_sub -h 127.0.0.1 -t health/test -C 1 -W 5 | grep ping &
# Publish test message
mosquitto_pub -h 127.0.0.1 -t health/test -m "ping" -q 1

# Wait for the subscriber to complete
wait $!

