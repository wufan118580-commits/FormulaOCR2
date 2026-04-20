@echo off
chcp 65001 >nul
REM Formula Recognition Software Windows Simple Packaging Script
REM For quick packaging tests

echo.
echo Formula Recognition Software - Windows Packaging Tool
echo =====================================================
echo.

REM 1. Check PyInstaller
echo [1/4] Checking PyInstaller...
python -c "import pyinstaller" 2>nul
if errorlevel 1 (
    echo   PyInstaller not found, installing...
    pip install pyinstaller
    if errorlevel 1 (
        echo   [ERROR] Installation failed! Please install manually: pip install pyinstaller
        pause
        exit /b 1
    )
    echo   [SUCCESS] PyInstaller installed successfully
) else (
    echo   [OK] PyInstaller is already installed
)

REM 2. Create directories
echo [2/4] Preparing directories...
if not exist "dist" mkdir dist
if not exist "build" mkdir build

REM 3. Select packaging mode
echo [3/4] Select packaging mode...
echo.
echo   Please select packaging mode:
echo   1) Single file mode (single exe, easy to distribute)
echo   2) Directory mode (more stable, suitable for testing)
echo.
set /p choice="Enter option (1 or 2): "

if "%choice%"=="1" (
    set MODE=--onefile
    echo   Selected single file mode
) else if "%choice%"=="2" (
    set MODE=
    echo   Selected directory mode
) else (
    echo   Invalid selection, using directory mode
    set MODE=
)

REM 4. Execute packaging
echo [4/4] Starting packaging...
echo   This process may take a few minutes, please wait...
echo.

pyinstaller ^
    %MODE% ^
    --windowed ^
    --name FormulaRecognition ^
    --add-data "resources;resources" ^
    --add-data "config.py;." ^
    --hidden-import PyQt6.QtWebEngineWidgets ^
    --hidden-import PyQt6.QtWebEngineCore ^
    --hidden-import pynput ^
    --hidden-import latex2sympy2 ^
    --hidden-import screeninfo ^
    main.py

if errorlevel 1 (
    echo.
    echo [ERROR] Packaging failed!
    echo Please check error messages and ensure:
    echo   1. All dependencies are installed: pip install -r requirements.txt
    echo   2. Python version is 3.7+
    echo   3. There is enough disk space
    pause
    exit /b 1
)

echo.
echo [SUCCESS] Packaging completed!
echo.
echo Output location:
if "%choice%"=="1" (
    echo   dist\FormulaRecognition.exe
) else (
    echo   dist\FormulaRecognition\FormulaRecognition.exe
)
echo.
echo Important notes:
echo   1. First run may be slow (file extraction)
echo   2. Ensure network connection (required for API access)
echo   3. To change API configuration, edit config.py in dist folder
echo.
echo Press any key to test run...
pause >nul

if "%choice%"=="1" (
    if exist "dist\FormulaRecognition.exe" (
        start "" "dist\FormulaRecognition.exe"
    )
) else (
    if exist "dist\FormulaRecognition\FormulaRecognition.exe" (
        start "" "dist\FormulaRecognition\FormulaRecognition.exe"
    )
)

echo.
echo Packaging completed! Press any key to exit...
pause >nul