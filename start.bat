@echo off
title SAKJI AI - Starting...
color 0A

echo.
echo  ====================================================
echo   SAKJI AI - Personal AI Computer Assistant
echo  ====================================================
echo.

REM Check if Ollama is running
echo [1/5] Checking Ollama...
curl -s http://localhost:11434/api/tags >nul 2>&1
if %errorlevel% neq 0 (
    echo  [!] Ollama is not running. Starting Ollama...
    start "" "ollama" serve
    timeout /t 5 /nobreak >nul
    curl -s http://localhost:11434/api/tags >nul 2>&1
    if %errorlevel% neq 0 (
        echo  [ERROR] Could not start Ollama. Please start it manually.
        echo  Run: ollama serve
        pause
        exit /b 1
    )
)
echo  [OK] Ollama is running.

REM Check if model is available
echo [2/5] Checking model qwen2.5:3b...
ollama list 2>nul | findstr "qwen2.5:3b" >nul 2>&1
if %errorlevel% neq 0 (
    echo  [!] Model qwen2.5:3b not found. Pulling...
    ollama pull qwen2.5:3b
    if %errorlevel% neq 0 (
        echo  [ERROR] Failed to pull model.
        pause
        exit /b 1
    )
)
echo  [OK] Model ready.

REM Kill existing backend if running
echo [3/5] Starting backend...
for /f "tokens=5" %%a in ('netstat -aon ^| findstr ":8888" ^| findstr "LISTENING" 2^>nul') do (
    taskkill /F /PID %%a >nul 2>&1
)
timeout /t 1 /nobreak >nul

REM Start backend
start "SAKJI AI Backend" /MIN cmd /c "cd /d %~dp0backend && python main.py > ..\logs\backend.log 2>&1"
echo  [OK] Backend starting on http://localhost:8888

REM Wait for backend
echo  Waiting for backend to initialize...
timeout /t 4 /nobreak >nul
curl -s http://localhost:8888/api/health >nul 2>&1
if %errorlevel% neq 0 (
    timeout /t 4 /nobreak >nul
)

REM Start frontend
echo [4/5] Starting frontend...
for /f "tokens=5" %%a in ('netstat -aon ^| findstr ":5173" ^| findstr "LISTENING" 2^>nul') do (
    taskkill /F /PID %%a >nul 2>&1
)
start "SAKJI AI Frontend" /MIN cmd /c "cd /d %~dp0frontend && npm run dev > ..\logs\frontend.log 2>&1"
echo  [OK] Frontend starting on http://localhost:5173
timeout /t 3 /nobreak >nul

echo [5/5] Done!
echo.
echo  ====================================================
echo   ACCESS INFORMATION
echo  ====================================================
echo.

REM Get local IP
for /f "tokens=2 delims=:" %%a in ('ipconfig ^| findstr /C:"IPv4 Address"') do (
    for /f "tokens=1" %%b in ("%%a") do (
        echo   Local (this PC):  http://localhost:8888
        echo   Network:          http://%%b:8888
    )
)

echo.
echo   Backend API:      http://localhost:8888
echo   API Docs:         http://localhost:8888/api/docs
echo.
echo   Default login:    sakji / sakji123
echo   Change in .env before remote use!
echo.
echo  ====================================================
echo.
echo  Press any key to open SAKJI AI in your browser...
pause >nul
start "" "http://localhost:5173"
