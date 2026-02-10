#!/bin/bash

# Scilndex Auto-Deploy & Launcher for macOS/Linux

echo "=============================================="
echo "      Scilndex Auto-Deploy & Launcher"
echo "=============================================="
echo ""

# Check for Python
if ! command -v python3 &> /dev/null; then
    echo "[ERROR] Python 3 is not installed or not in PATH."
    echo "Please install Python 3.8+ and try again."
    exit 1
fi

# Check for Node.js
if ! command -v npm &> /dev/null; then
    echo "[ERROR] Node.js is not installed or not in PATH."
    echo "Please install Node.js 16+ and try again."
    exit 1
fi

echo "[1/4] Setting up Backend..."
cd backend || exit

# Create virtual environment if it doesn't exist
if [ ! -d "venv" ]; then
    echo "   - Creating virtual environment..."
    python3 -m venv venv
fi

# Activate virtual environment
source venv/bin/activate

echo "   - Checking/Installing dependencies..."
pip install -r requirements.txt

# Handle .env file
if [ ! -f ".env" ]; then
    echo ""
    echo "[WARNING] .env file not found in backend."
    echo "You need to set DASHBOARD_API_KEY."
    echo "Creating a default .env from example..."
    cp .env.example .env
    echo "Please edit backend/.env and add your API key."
    # Try to open with default editor or just warn
    if command -v open &> /dev/null; then
        open -e .env
    else
        echo "Could not open editor automatically. Please edit backend/.env manually."
    fi
fi

cd ..

echo "[2/4] Setting up Frontend..."
cd frontend || exit

if [ ! -d "node_modules" ]; then
    echo "   - Installing dependencies (this may take a minute)..."
    npm install
fi

cd ..

echo "[3/4] Launching Services..."

# Function to handle cleanup on exit
cleanup() {
    echo "Stopping servers..."
    kill $BACKEND_PID $FRONTEND_PID 2>/dev/null
    exit
}

trap cleanup SIGINT

# Start Backend in background
echo "   - Starting Backend Server (Port 8081)..."
cd backend || exit
source venv/bin/activate
uvicorn main:app --reload --port 8081 &
BACKEND_PID=$!
cd ..

# Start Frontend in background
echo "   - Starting Frontend Server..."
cd frontend || exit
npm run dev -- --host &
FRONTEND_PID=$!
cd ..

echo ""
echo "=============================================="
echo "[4/4] Setup Complete!"
echo "Services are running."
echo "Frontend usually runs at http://localhost:5173"
echo "Press Ctrl+C to stop both servers."
echo "=============================================="
echo ""

# Keep script running to maintain processes
wait
