#!/bin/bash

PORT=8000
HOST="0.0.0.0"
LOG_FILE="backend.log"
PID_FILE="backend.pid"
VENV_DIR=".venv"

# ── Virtual environment setup ─────────────────────────────────────
if [ ! -d "$VENV_DIR" ]; then
    echo "Creating virtual environment..."
    python3 -m venv "$VENV_DIR"
fi

source "$VENV_DIR/bin/activate"

# Install/sync dependencies if requirements.txt is newer than the venv marker
MARKER="$VENV_DIR/.installed"
if [ ! -f "$MARKER" ] || [ "requirements.txt" -nt "$MARKER" ]; then
    echo "Installing dependencies..."
    pip install -q -r requirements.txt && touch "$MARKER"
fi

# Check if something is running on the port
kill_on_port() {
    local pids
    pids=$(lsof -ti :"$PORT" 2>/dev/null)
    if [ -n "$pids" ]; then
        echo "Found process(es) on port $PORT: $pids"
        echo "Stopping..."
        kill "$pids" 2>/dev/null
        sleep 2
        # Force kill if still running
        pids=$(lsof -ti :"$PORT" 2>/dev/null)
        if [ -n "$pids" ]; then
            echo "Force killing..."
            kill -9 "$pids" 2>/dev/null
            sleep 1
        fi
        echo "Stopped."
    fi
}

# Also kill any tracked PID from previous run
if [ -f "$PID_FILE" ]; then
    OLD_PID=$(cat "$PID_FILE")
    if kill -0 "$OLD_PID" 2>/dev/null; then
        echo "Stopping previous backend (PID $OLD_PID)..."
        kill "$OLD_PID" 2>/dev/null
        sleep 2
        kill -9 "$OLD_PID" 2>/dev/null
    fi
    rm -f "$PID_FILE"
fi

kill_on_port

# Start the backend
echo "Starting backend on $HOST:$PORT..."
"$VENV_DIR/bin/uvicorn" app.main:app --host "$HOST" --port "$PORT" >> "$LOG_FILE" 2>&1 &
APP_PID=$!
echo $APP_PID > "$PID_FILE"

# Wait briefly and confirm it started
sleep 2
if kill -0 "$APP_PID" 2>/dev/null; then
    echo "Backend started (PID $APP_PID). Logs: $LOG_FILE"
else
    echo "Backend failed to start. Check $LOG_FILE for details."
    rm -f "$PID_FILE"
    exit 1
fi
