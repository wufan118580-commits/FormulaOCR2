#!/bin/bash
# Linux/macOS 启动脚本

# 设置环境变量（根据需要取消注释）
# export FORMULA_API_URL=http://42.194.146.142:8000/api/v1/formula/recognize
# export FORMULA_API_KEY=sk-你的密钥
# export FORMULA_API_TIMEOUT=30

# 检查Python是否安装
if ! command -v python3 &> /dev/null; then
    echo "Python3未安装"
    exit 1
fi

# 安装依赖（可选）
# pip3 install -r requirements.txt

# 启动应用
python3 main.py