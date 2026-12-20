@echo off
chcp 65001 >nul
python scripts\setup_env.py
if errorlevel 1 exit /b 1
docker compose up --build -d
if errorlevel 1 exit /b 1
echo.
echo PCValue: http://localhost:5000
echo ML API:  http://localhost:8000/docs
pause
