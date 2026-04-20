@echo off
chcp 65001 >nul
REM Formula Recognition Software Windows EXE Packaging Script
REM Ensure running in virtual environment with all dependencies installed

echo.
echo ========================================
echo   Formula Recognition - Windows EXE Packaging
echo ========================================
echo.

REM Check if Python is installed
python --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python not installed or not in PATH
    pause
    exit /b 1
)

REM Check if pyinstaller is installed
python -c "import pyinstaller" >nul 2>&1
if errorlevel 1 (
    echo [INFO] PyInstaller not found, installing...
    pip install pyinstaller
    if errorlevel 1 (
        echo [ERROR] PyInstaller installation failed
        pause
        exit /b 1
    )
    echo [SUCCESS] PyInstaller installed successfully
)

echo.
echo [INFO] Starting application packaging...

REM Create temporary packaging directories
if not exist "dist" mkdir dist
if not exist "build" mkdir build

REM Use PyInstaller packaging
REM --onefile: package as single EXE file
REM --windowed: no console window
REM --name: executable file name
REM --icon: application icon (if exists)
REM --add-data: include resource files

set RESOURCES_DIR=resources
set ICON_PATH=resources\icon.svg
set ICON_ICO=resources\icon.ico

REM Create spec file (adjust manually if needed)
echo [INFO] Generating PyInstaller spec file...

python -c "
import PyInstaller.__main__
import os

# Resource file handling
resources_dir = 'resources'
datas = []
for root, dirs, files in os.walk(resources_dir):
    for file in files:
        src = os.path.join(root, file)
        # Calculate relative path to resources_dir
        rel_path = os.path.relpath(root, resources_dir)
        if rel_path == '.':
            dest = 'resources'
        else:
            dest = os.path.join('resources', rel_path)
        datas.append((src, dest))

# Add other files to include
additional_files = ['config.py', 'requirements.txt', 'README.md']
for f in additional_files:
    if os.path.exists(f):
        datas.append((f, '.'))

opts = [
    '--name=FormulaRecognition',
    '--onefile',
    '--windowed',
    '--clean',
    '--noupx',
    '--debug=all',  # Debug info, remove for production
]

# Add ICO icon if exists
if os.path.exists('resources/icon.ico'):
    opts.append('--icon=resources/icon.ico')

# Add data files
for src, dest in datas:
    opts.append(f'--add-data={src};{dest}')

# PyQt6 related hidden imports
hidden_imports = [
    'PyQt6.QtCore',
    'PyQt6.QtGui', 
    'PyQt6.QtWidgets',
    'PyQt6.QtWebEngineWidgets',
    'PyQt6.QtWebEngineCore',
    'PyQt6.QtWebEngine',
    'PyQt6.QtNetwork',
    'PyQt6.QtPrintSupport',
    # Other potentially needed modules
    'pynput',
    'pynput.mouse',
    'pynput.keyboard',
    'screeninfo',
    'latex2sympy2',
    'numpy',
    'requests',
    'PIL',
    'PIL.Image',
    'PIL.ImageGrab',
]

for imp in hidden_imports:
    opts.append(f'--hidden-import={imp}')

# Add binary file exclusions (optional)
opts.extend([
    '--exclude-module=tkinter',
    '--exclude-module=matplotlib',
])

# Build command
opts.append('main.py')

print('PyInstaller options:')
for opt in opts:
    print(f'  {opt}')
" > spec_config.py

echo.
echo [INFO] Executing PyInstaller packaging...

REM Actually execute PyInstaller command
pyinstaller ^
    --name FormulaRecognition ^
    --onefile ^
    --windowed ^
    --clean ^
    --noupx ^
    --add-data="resources;resources" ^
    --add-data="config.py;." ^
    --hidden-import=PyQt6.QtCore ^
    --hidden-import=PyQt6.QtGui ^
    --hidden-import=PyQt6.QtWidgets ^
    --hidden-import=PyQt6.QtWebEngineWidgets ^
    --hidden-import=PyQt6.QtWebEngineCore ^
    --hidden-import=PyQt6.QtWebEngine ^
    --hidden-import=PyQt6.QtNetwork ^
    --hidden-import=pynput ^
    --hidden-import=pynput.mouse ^
    --hidden-import=pynput.keyboard ^
    --hidden-import=screeninfo ^
    --hidden-import=latex2sympy2 ^
    --hidden-import=requests ^
    --hidden-import=PIL ^
    --hidden-import=PIL.Image ^
    --hidden-import=PIL.ImageGrab ^
    main.py

if errorlevel 1 (
    echo [ERROR] Packaging failed!
    pause
    exit /b 1
)

echo.
echo [SUCCESS] Packaging completed!
echo.
echo Generated files:
echo   dist\FormulaRecognition.exe - Main application
echo.
echo [NOTE] Before running the application, ensure:
echo   1. Network connection is available (required for API access)
echo   2. Configure config.py or set environment variables
echo   3. First run may be slow (extraction process)
echo.
echo To test the application, run:
echo   dist\FormulaRecognition.exe
echo.
pause