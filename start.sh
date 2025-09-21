#!/bin/bash

# CYART Start Script
echo "🚀 Starting CYART AI Terminal..."

# Kill any existing backend processes
pkill -f "python3 server.py" 2>/dev/null || true
sleep 2

# Start backend server
echo "🔧 Starting backend server..."
cd backend
python3 server.py &
BACKEND_PID=$!
cd ..

# Wait for backend to start
echo "⏳ Waiting for backend to start..."
for i in {1..10}; do
    if curl -s http://localhost:8000 > /dev/null 2>&1; then
        echo "✅ Backend started successfully (PID: $BACKEND_PID)"
        break
    fi
    sleep 1
done

# Check if backend started
if ! curl -s http://localhost:8000 > /dev/null 2>&1; then
    echo "❌ Backend failed to start"
    exit 1
fi

# Start frontend
echo "🎨 Starting frontend..."
cd frontend
npm start

# Cleanup on exit
trap "echo '🛑 Stopping backend...'; kill $BACKEND_PID 2>/dev/null" EXIT
