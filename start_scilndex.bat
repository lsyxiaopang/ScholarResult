@echo off
setlocal
title Scilndex Launcher

echo ==============================================
echo       Scilndex Auto-Deploy & Launcher
echo ==============================================
echo.

:: Check for Python
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo [ERROR] Python is not installed or not in PATH.
    echo Please install Python 3.8+ and try again.
    pause
    exit /b 1
)

:: Check for Node.js
npm --version >nul 2>&1
if %errorlevel% neq 0 (
    echo [ERROR] Node.js is not installed or not in PATH.
    echo Please install Node.js 16+ and try again.
    pause
    exit /b 1
)

echo [1/4] Setting up Backend...
cd backend

if not exist venv (
    echo    - Creating virtual environment...
    python -m venv venv
)

if not exist venv\Scripts\activate.bat (
    echo [ERROR] Virtual environment creation failed.
    pause
    exit /b 1
)

call venv\Scripts\activate.bat

echo    - Checking/Installing dependencies...
pip install -r requirements.txt

if not exist .env (
    echo.
    echo [WARNING] .env file not found in backend.
    echo You need to set DASHBOARD_API_KEY.
    echo Creating a default .env from example...
    copy .env.example .env >nul
    echo Please edit backend/.env and add your API key.
    notepad .env
)

cd ..

echo [2/4] Setting up Frontend...
cd frontend

if not exist node_modules (
    echo    - Installing dependencies (this may take a minute)...
    call npm install
)

cd ..

echo [3/4] Launching Services...

:: Start Backend in a new window
echo    - Starting Backend Server (Port 8081)...
start "Scilndex Backend" cmd /k "cd backend && call venv\Scripts\activate && uvicorn main:app --reload --port 8081"

:: Start Frontend in a new window
echo    - Starting Frontend Server...
cd frontend
start "Scilndex Frontend" cmd /k "npm run dev"

echo.
echo ==============================================
echo [4/4] Setup Complete!
echo Services are running in separate windows.
echo Frontend usually runs at http://localhost:5173
echo ==============================================
echo.
pause
