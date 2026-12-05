@echo off
cd /d "%~dp0"
where py >nul 2>nul
if errorlevel 1 (
  start "COAST CITY Server" python server.py
) else (
  start "COAST CITY Server" py -3 server.py
)
timeout /t 2 /nobreak >nul
start "" http://localhost:8080/
