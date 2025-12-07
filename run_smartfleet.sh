#!/bin/bash

# -------------------------------
# SmartFleet Simulator + CLI Runner
# -------------------------------

# Paths to scripts
SIMULATOR_SCRIPT="simulator/device_simulator.py"    # your simulator file
CLI_SCRIPT="interface/send_command_cli.py"                # your CLI file
CONFIG_FILE="config.json"

# Check that files exist
if [ ! -f "$SIMULATOR_SCRIPT" ]; then
    echo "❌ Simulator script not found: $SIMULATOR_SCRIPT"
    exit 1
fi
if [ ! -f "$CLI_SCRIPT" ]; then
    echo "❌ CLI script not found: $CLI_SCRIPT"
    exit 1
fi

# Start simulator in background
echo "$(date '+%H:%M:%S') Starting IoT simulator..."
python3 "$SIMULATOR_SCRIPT" &
SIM_PID=$!

# Give simulator a few seconds to connect
sleep 3

# Start CLI in foreground
echo "$(date '+%H:%M:%S') Starting SmartFleet CLI..."
python3 "$CLI_SCRIPT"

# When CLI exits, stop the simulator
echo "$(date '+%H:%M:%S') Stopping simulator..."
kill $SIM_PID

echo "$(date '+%H:%M:%S') Done."
