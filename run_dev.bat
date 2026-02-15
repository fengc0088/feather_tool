@echo off
chcp 65001 >nul
setlocal

REM 在工具目录内创建虚拟环境并运行（开发模式）
if not exist ".venv\Scripts\python.exe" (
    echo [1/3] 创建虚拟环境...
    py -3 -m venv .venv
)

echo [2/3] 安装依赖...
".venv\Scripts\python.exe" -m pip install -U pip
".venv\Scripts\python.exe" -m pip install -r requirements.txt

echo [3/3] 启动程序...
".venv\Scripts\python.exe" app.py

endlocal
