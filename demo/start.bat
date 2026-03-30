@echo off
chcp 65001 > nul
echo.
echo ╔═══════════════════════════════════════╗
echo ║      X-Fetcher 最小化演示启动器       ║
echo ╚═══════════════════════════════════════╝
echo.

REM 检查 Python
python --version > nul 2>&1
if errorlevel 1 (
    echo ❌ 请先安装 Python 3.x
    pause
    exit /b 1
)

echo 📦 检查依赖...
python -c "import fetch_x" > nul 2>&1
if errorlevel 1 (
    echo 🔧 正在安装依赖...
    pip install requests -q
)

echo.
echo 🚀 启动演示服务器...
echo 📍 访问地址: http://localhost:8080
echo.
echo 按 Ctrl+C 停止服务器
echo.

cd /d "%~dp0"
python server.py

pause