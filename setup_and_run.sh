#!/bin/bash

# Scouts Social Platform - Complete Setup and Run Script
# This script builds the frontend and starts the server

echo "======================================================================"
echo "  Scouts Social Platform - Setup and Start"
echo "======================================================================"
echo ""

# Check if Node.js is installed
if ! command -v node &> /dev/null; then
    echo "❌ Node.js is not installed!"
    echo "   Please install Node.js from https://nodejs.org/"
    echo "   Then run this script again."
    exit 1
fi

echo "✓ Node.js found: $(node --version)"

# Check if Python is installed
if ! command -v python3 &> /dev/null; then
    echo "❌ Python 3 is not installed!"
    echo "   Please install Python 3 from https://www.python.org/"
    exit 1
fi

echo "✓ Python found: $(python3 --version)"

# Activate virtual environment if it exists
if [ -d "venv" ]; then
    echo "✓ Activating virtual environment..."
    source venv/bin/activate
else
    echo "⚠ Virtual environment not found. Creating one..."
    python3 -m venv venv
    source venv/bin/activate
    echo "✓ Virtual environment created"
fi

# Install Python dependencies
echo ""
echo "📦 Installing Python dependencies..."
pip install -q -r requirements.txt
echo "✓ Python dependencies installed"

# Build React frontend
echo ""
echo "🔨 Building React frontend..."
cd client

# Install npm dependencies if needed
if [ ! -d "node_modules" ]; then
    echo "   Installing npm dependencies (this may take a few minutes)..."
    npm install
fi

# Build the frontend
echo "   Building production bundle..."
npm run build

if [ $? -eq 0 ]; then
    echo "✓ Frontend built successfully"
else
    echo "❌ Frontend build failed!"
    exit 1
fi

cd ..

# Start the server
echo ""
echo "======================================================================"
echo "  Starting Server"
echo "======================================================================"
echo ""

# Check if port argument is provided
if [ -z "$1" ]; then
    echo "Using default port 5000"
    echo "To use a different port, run: ./setup_and_run.sh 8080"
    echo ""
    python3 run_server.py
else
    echo "Using port $1"
    echo ""
    python3 run_server.py --port "$1"
fi
