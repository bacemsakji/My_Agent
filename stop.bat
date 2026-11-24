@echo off
title SAKJI AI - Stopping...
echo Stopping SAKJI AI...

for /f "tokens=5" %%a in ('netstat -aon ^| findstr ":8888" ^| findstr "LISTENING" 2^>nul') do taskkill /F /PID %%a >nul 2>&1
for /f "tokens=5" %%a in ('netstat -aon ^| findstr ":5173" ^| findstr "LISTENING" 2^>nul') do taskkill /F /PID %%a >nul 2>&1

echo Done. SAKJI AI stopped.
timeout /t 2 /nobreak >nul
