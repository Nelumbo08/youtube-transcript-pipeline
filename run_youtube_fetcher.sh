#!/bin/bash

echo "====================================="
echo " YouTube Playlist Fetcher"
echo "====================================="
echo ""

# Check if Python 3 is installed
if ! command -v python3 &> /dev/null; then
    echo "ERROR: Python 3 is not installed"
    echo "Please install Python 3 from https://www.python.org/downloads/"
    read -p "Press Enter to exit..."
    exit 1
fi

echo "Starting YouTube Playlist Fetcher..."
echo ""

# Run the Python script
python3 simple_youtube_playlist_fetcher.py

echo ""
echo "====================================="
echo "Process completed!"
echo "====================================="
read -p "Press Enter to exit..."