#!/bin/bash

# GoodPass API Data Fetching Pipeline
# This script runs the complete data fetching pipeline

echo "🚀 GoodPass API Data Fetching Pipeline"
echo "======================================"

# Get the directory where this script is located
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
echo "📁 Script directory: $SCRIPT_DIR"

# Change to the script directory
cd "$SCRIPT_DIR"

# Check if Python is available
if ! command -v python3 &> /dev/null; then
    echo "❌ Python3 is not installed or not in PATH"
    exit 1
fi

# Check if pip is available
if ! command -v pip &> /dev/null && ! command -v pip3 &> /dev/null; then
    echo "❌ pip is not installed or not in PATH"
    exit 1
fi

# Activate virtual environment if it exists
if [ -d "../.venv" ]; then
    echo "🔧 Activating virtual environment..."
    source ../.venv/bin/activate
elif [ -d ".venv" ]; then
    echo "🔧 Activating virtual environment..."
    source .venv/bin/activate
fi

# Run the Python pipeline script
echo "🚀 Starting pipeline..."
python3 run_all.py

# Check exit status
if [ $? -eq 0 ]; then
    echo ""
    echo "🎉 Pipeline completed successfully!"
    echo "📁 Check the generated files in: $SCRIPT_DIR"
else
    echo ""
    echo "💥 Pipeline failed!"
    exit 1
fi
