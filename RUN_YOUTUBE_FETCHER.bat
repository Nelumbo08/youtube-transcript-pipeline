@echo off
echo =====================================
echo  YouTube Playlist Fetcher
echo =====================================
echo.

REM Check if Python is installed
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo ERROR: Python is not installed or not in PATH
    echo Please install Python from https://www.python.org/downloads/
    pause
    exit /b 1
)

echo Starting YouTube Playlist Fetcher...
echo.

REM Run the Python script
python simple_youtube_playlist_fetcher.py

echo.
echo =====================================
echo Process completed!
echo =====================================
pause