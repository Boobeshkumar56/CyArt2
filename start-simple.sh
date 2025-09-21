#!/bin/bash

# Simple CYART Start Script
echo "🚀 Starting CYART AI Terminal..."

# Kill any existing processes
pkill -f "python3 server.py" 2>/dev/null || true
pkill -f "electron" 2>/dev/null || true
sleep 1

# Start backend
echo "🔧 Starting backend server..."
cd backend
python3 server.py &
BACKEND_PID=$!
echo "Backend starting (PID: $BACKEND_PID)..."
cd ..

# Give backend more time to start
sleep 8

# Start frontend
echo "🎨 Starting frontend..."
cd frontend
npm start &
FRONTEND_PID=$!

echo ""
echo "✅ CYART is starting!"
echo "🔍 Backend: http://localhost:8000"
echo "🎯 Frontend: Electron window"
echo ""
echo "Press Ctrl+C to stop all processes"

# Wait for user interrupt
trap "echo '🛑 Stopping all processes...'; kill $BACKEND_PID $FRONTEND_PID 2>/dev/null; exit 0" INT
wait
