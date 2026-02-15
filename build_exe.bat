@echo off
chcp 65001 >nul
setlocal

REM 打包：生成 dist\FeatherViewer\FeatherViewer.exe
if not exist ".venv\Scripts\python.exe" (
    echo [1/4] 创建虚拟环境...
    py -3 -m venv .venv
)

echo [2/4] 安装依赖...
".venv\Scripts\python.exe" -m pip install -U pip
".venv\Scripts\python.exe" -m pip install -r requirements-build.txt

echo [3/4] 清理旧构建...
if exist build rmdir /s /q build
if exist dist rmdir /s /q dist

echo [4/4] 执行 Nuitka 打包...
".venv\Scripts\python.exe" -m nuitka ^
  --onefile ^
  --windows-console-mode=disable ^
  --enable-plugin=tk-inter ^
  --include-package=tkinterdnd2 ^
  --assume-yes-for-downloads ^
  --output-dir=dist\FeatherViewer ^
  --output-filename=FeatherViewer.exe ^
  --company-name=QQ751680280 ^
  --product-name="Feather Viewer" ^
  --file-version=1.0.1.0 ^
  --product-version=1.0.1.0 ^
  --file-description="Feather Viewer" ^
  --copyright="Author: QQ751680280" ^
  app.py

echo.
echo 打包完成：dist\FeatherViewer\FeatherViewer.exe
pause

endlocal
