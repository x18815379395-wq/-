@echo off
REM 安装依赖并运行Web应用的批处理脚本

echo 检查Python是否已安装...
python --version >nul 2>&1
if errorlevel 1 (
    echo Python未安装或未添加到PATH。请先安装Python 3.8或更高版本。
    echo 从 https://www.python.org/downloads/ 下载Python
    pause
    exit /b 1
)

echo Python已找到，正在安装依赖...
pip install -r requirements.txt
if errorlevel 1 (
    echo 依赖安装失败
    pause
    exit /b 1
)

echo 依赖安装完成，正在启动Web应用...
python web_app.py

pause