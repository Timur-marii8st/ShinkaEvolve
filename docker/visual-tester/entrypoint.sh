#!/bin/bash
set -e

# Start Xvfb (virtual display)
echo "Starting Xvfb..."
Xvfb :99 -screen 0 1920x1080x24 -ac +extension GLX +render -noreset &
XVFB_PID=$!

# Wait for Xvfb to start
sleep 2

# Trap SIGTERM and SIGINT to gracefully shutdown
trap "echo 'Shutting down...'; kill $XVFB_PID; exit 0" SIGTERM SIGINT

# Execute the command
echo "Starting visual tester..."
exec "$@"
