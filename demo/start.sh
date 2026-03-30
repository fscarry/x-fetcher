#!/bin/bash

echo ""
echo "╔═══════════════════════════════════════╗"
echo "║      X-Fetcher 最小化演示启动器       ║"
echo "╚═══════════════════════════════════════╝"
echo ""

# 检查 Python
if ! command -v python3 &> /dev/null; then
    echo "❌ 请先安装 Python 3.x"
    exit 1
fi

echo "📦 检查依赖..."
python3 -c "import fetch_x" 2> /dev/null || {
    echo "🔧 正在安装依赖..."
    pip3 install requests -q
}

echo ""
echo "🚀 启动演示服务器..."
echo "📍 访问地址: http://localhost:8080"
echo ""
echo "按 Ctrl+C 停止服务器"
echo ""

cd "$(dirname "$0")"
python3 server.py