@echo off
chcp 65001 >nul
title Carto — 城市地图海报生成器

echo ╔══════════════════════════════════════════╗
echo ║        Carto — 城市地图海报生成器        ║
echo ║       一键启动脚本 (WSL 版本)            ║
echo ╚══════════════════════════════════════════╝
echo.

REM ── 检测 WSL ──
where wsl >nul 2>nul
if %errorlevel% neq 0 (
    echo ✗ 未找到 WSL。请安装 Windows Subsystem for Linux。
    pause
    exit /b 1
)

REM ── 项目路径 ──
set WSL_PROJECT=/mnt/e/HermesCodingProjects/2026-05-29/Carto
set VENV_DIR=%WSL_PROJECT%/.venv

echo [1/4] 检查 Python 环境...
wsl bash -c "cd %WSL_PROJECT% && \
    if [ ! -d .venv ]; then \
        echo '  创建虚拟环境...' && \
        python3 -m venv .venv; \
    fi && \
    source .venv/bin/activate && \
    pip install --quiet -e . 2>/dev/null || pip install --quiet osmnx matplotlib shapely numpy pyyaml click fastapi uvicorn 2>/dev/null"

if %errorlevel% neq 0 (
    echo ⚠ 依赖安装可能不完全，继续尝试启动...
)

echo [2/4] 检查主题预览图...
wsl bash -c "cd %WSL_PROJECT% && ls output/previews/*.png >/dev/null 2>&1 || echo '  预览图未生成，启动后首次访问会自动生成'"

echo [3/4] 启动本地服务器...
echo.
echo   🌐 访问地址: http://localhost:8000
echo   📍 按 Ctrl+C 停止服务器
echo.

REM ── 启动 Uvicorn + 打开浏览器 ──
start http://localhost:8000
wsl bash -c "cd %WSL_PROJECT% && source .venv/bin/activate && python3 -m uvicorn frontend.app:app --host 0.0.0.0 --port 8000"

echo.
echo 服务器已停止。
pause
