@echo off
chcp 65001 >nul
REM Windows startup script
REM Set environment variables (uncomment as needed)
REM set FORMULA_API_URL=http://42.194.146.142:8000/api/v1/formula/recognize
REM set FORMULA_API_KEY=sk-your-key
REM set FORMULA_API_TIMEOUT=30

REM Check if Python is installed
python --version >nul 2>&1
if errorlevel 1 (
    echo Python not installed or not in PATH
    pause
    exit /b 1
)

REM Install dependencies (optional)
REM pip install -r requirements.txt

REM Launch application
python main.py