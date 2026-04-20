#!/bin/bash

# 公式识别软件 Linux/macOS EXE 打包脚本
# 使用方法: chmod +x build_exe.sh && ./build_exe.sh

set -e

echo
echo "========================================"
echo "   公式识别软件 - Linux/macOS 打包"
echo "========================================"
echo

# 检查Python
if ! command -v python3 &> /dev/null; then
    echo "[错误] Python3未安装"
    exit 1
fi

# 检查pip
if ! command -v pip3 &> /dev/null; then
    echo "[错误] pip3未安装"
    exit 1
fi

# 检查pyinstaller
if ! python3 -c "import pyinstaller" 2>/dev/null; then
    echo "[信息] PyInstaller未安装，正在安装..."
    pip3 install pyinstaller
    if [ $? -ne 0 ]; then
        echo "[错误] PyInstaller安装失败"
        exit 1
    fi
    echo "[成功] PyInstaller安装完成"
fi

echo
echo "[信息] 检查系统依赖..."

# 检查系统依赖（Linux specific）
if [[ "$OSTYPE" == "linux-gnu"* ]]; then
    echo "[信息] 检测到Linux系统，检查Qt WebEngine依赖..."
    
    # 检查常见Linux发行版
    if command -v apt-get &> /dev/null; then
        # Debian/Ubuntu
        echo "[信息] 检测到Debian/Ubuntu系统"
        if ! dpkg -l | grep -q libqt5webengine5; then
            echo "[警告] 缺少libqt5webengine5，WebEngine可能无法工作"
            echo "       建议安装: sudo apt-get install libqt5webengine5 libqt5webenginecore5"
        fi
    elif command -v dnf &> /dev/null; then
        # Fedora/RHEL
        echo "[信息] 检测到Fedora/RHEL系统"
        if ! rpm -q qt5-qtwebengine &> /dev/null; then
            echo "[警告] 缺少qt5-qtwebengine，WebEngine可能无法工作"
            echo "       建议安装: sudo dnf install qt5-qtwebengine"
        fi
    elif command -v pacman &> /dev/null; then
        # Arch Linux
        echo "[信息] 检测到Arch Linux系统"
        if ! pacman -Q qt5-webengine &> /dev/null; then
            echo "[警告] 缺少qt5-webengine，WebEngine可能无法工作"
            echo "       建议安装: sudo pacman -S qt5-webengine"
        fi
    fi
elif [[ "$OSTYPE" == "darwin"* ]]; then
    echo "[信息] 检测到macOS系统"
    # macOS通常已包含所需依赖
fi

echo
echo "[信息] 开始打包应用..."

# 创建目录
mkdir -p dist
mkdir -p build

# 准备图标（如果有）
ICON_FILE=""
if [[ -f "resources/icon.icns" ]]; then
    ICON_FILE="--icon=resources/icon.icns"
    echo "[信息] 使用resources/icon.icns作为应用图标"
elif [[ -f "resources/icon.svg" ]]; then
    echo "[信息] 发现SVG图标，建议转换为.icns（macOS）或.ico（Windows）以优化显示"
fi

# 执行PyInstaller打包
echo "[信息] 执行PyInstaller打包..."

if [[ "$OSTYPE" == "darwin"* ]]; then
    # macOS特定设置
    echo "[信息] macOS系统，使用.app打包模式"
    pyinstaller \
        --name FormulaRecognition \
        --windowed \
        --osx-bundle-identifier "com.formula.recognition" \
        $ICON_FILE \
        --add-data "resources:resources" \
        --add-data "config.py:." \
        --hidden-import PyQt6.QtCore \
        --hidden-import PyQt6.QtGui \
        --hidden-import PyQt6.QtWidgets \
        --hidden-import PyQt6.QtWebEngineWidgets \
        --hidden-import PyQt6.QtWebEngineCore \
        --hidden-import PyQt6.QtWebEngine \
        --hidden-import PyQt6.QtNetwork \
        --hidden-import pynput \
        --hidden-import pynput.mouse \
        --hidden-import pynput.keyboard \
        --hidden-import screeninfo \
        --hidden-import latex2sympy2 \
        --hidden-import numpy \
        --hidden-import requests \
        --hidden-import PIL \
        --hidden-import PIL.Image \
        --hidden-import PIL.ImageGrab \
        main.py
else
    # Linux
    echo "[信息] Linux系统，打包为可执行文件"
    
    # 询问是否需要单文件模式
    read -p "使用单文件模式？(y/n, 单文件可能影响WebEngine): " -n 1 -r
    echo
    if [[ $REPLY =~ ^[Yy]$ ]]; then
        ONEFILE="--onefile"
        echo "[信息] 使用单文件模式"
    else
        ONEFILE=""
        echo "[信息] 使用目录模式（推荐）"
    fi
    
    pyinstaller \
        --name FormulaRecognition \
        --windowed \
        $ONEFILE \
        --add-data "resources:resources" \
        --add-data "config.py:." \
        --hidden-import PyQt6.QtCore \
        --hidden-import PyQt6.QtGui \
        --hidden-import PyQt6.QtWidgets \
        --hidden-import PyQt6.QtWebEngineWidgets \
        --hidden-import PyQt6.QtWebEngineCore \
        --hidden-import PyQt6.QtWebEngine \
        --hidden-import PyQt6.QtNetwork \
        --hidden-import pynput \
        --hidden-import pynput.mouse \
        --hidden-import pynput.keyboard \
        --hidden-import screeninfo \
        --hidden-import latex2sympy2 \
        --hidden-import numpy \
        --hidden-import requests \
        --hidden-import PIL \
        --hidden-import PIL.Image \
        --hidden-import PIL.ImageGrab \
        main.py
fi

if [ $? -eq 0 ]; then
    echo
    echo "[成功] 打包完成！"
    echo
    echo "生成的文件："
    
    if [[ "$OSTYPE" == "darwin"* ]]; then
        echo "  dist/FormulaRecognition.app - macOS应用程序"
        echo
        echo "[提示] 在macOS上可能需要右键点击.app选择'打开'来绕过Gatekeeper"
    elif [[ -n "$ONEFILE" ]]; then
        echo "  dist/FormulaRecognition - 单文件可执行程序"
    else
        echo "  dist/FormulaRecognition/ - 应用程序目录"
        echo "  dist/FormulaRecognition/FormulaRecognition - 主程序"
    fi
    
    echo
    echo "[提示] 运行应用前请确保："
    echo "  1. 确保网络连接正常（需要访问API）"
    echo "  2. 配置config.py或设置环境变量"
    echo "  3. Linux用户可能需要安装截图工具（如gnome-screenshot）"
    echo
    echo "要测试应用，运行："
    if [[ "$OSTYPE" == "darwin"* ]]; then
        echo "  open dist/FormulaRecognition.app"
    elif [[ -n "$ONEFILE" ]]; then
        echo "  ./dist/FormulaRecognition"
    else
        echo "  ./dist/FormulaRecognition/FormulaRecognition"
    fi
else
    echo
    echo "[错误] 打包失败！"
    echo "请检查以上错误信息。"
    exit 1
fi

echo