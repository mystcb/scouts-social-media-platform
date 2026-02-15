@echo off
REM Scouts Social Platform - Complete Setup and Run Script
REM This script builds the frontend and starts the server

echo ======================================================================
echo   Scouts Social Platform - Setup and Start
echo ======================================================================
echo.

REM Check if Node.js is installed
where node >nul 2>nul
if %ERRORLEVEL% NEQ 0 (
    echo X Node.js is not installed!
    echo   Please install Node.js from https://nodejs.org/
    echo   Then run this script again.
    pause
    exit /b 1
)

echo + Node.js found
node --version

REM Check if Python is installed
where python >nul 2>nul
if %ERRORLEVEL% NEQ 0 (
    echo X Python is not installed!
    echo   Please install Python from https://www.python.org/
    pause
    exit /b 1
)

echo + Python found
python --version

REM Activate virtual environment if it exists
if exist "venv\Scripts\activate.bat" (
    echo + Activating virtual environment...
    call venv\Scripts\activate.bat
) else (
    echo ! Virtual environment not found. Creating one...
    python -m venv venv
    call venv\Scripts\activate.bat
    echo + Virtual environment created
)

REM Install Python dependencies
echo.
echo Installing Python dependencies...
pip install -q -r requirements.txt
echo + Python dependencies installed

REM Build React frontend
echo.
echo Building React frontend...
cd client

REM Install npm dependencies if needed
if not exist "node_modules" (
    echo   Installing npm dependencies (this may take a few minutes)...
    call npm install
)

REM Build the frontend
echo   Building production bundle...
call npm run build

if %ERRORLEVEL% NEQ 0 (
    echo X Frontend build failed!
    pause
    exit /b 1
)

echo + Frontend built successfully

cd ..

REM Start the server
echo.
echo ======================================================================
echo   Starting Server
echo ======================================================================
echo.

REM Check if port argument is provided
if "%1"=="" (
    echo Using default port 5000
    echo To use a different port, run: setup_and_run.bat 8080
    echo.
    python run_server.py
) else (
    echo Using port %1
    echo.
    python run_server.py --port %1
)
