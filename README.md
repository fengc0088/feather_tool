# Feather Viewer

这是一个 Feather 文件查看工具，可在任意目录运行和打包。

## 目录结构

- `app.py`：主程序（Tkinter GUI）
- `requirements.txt`：运行依赖
- `requirements-build.txt`：打包依赖
- `run_dev.bat`：一键安装并运行（开发模式）
- `build_exe.bat`：一键打包 EXE（Nuitka）

## 功能

- 支持打开 `.feather` 文件查看
- 支持拖拽文件到窗口/路径框自动加载（依赖 `tkinterdnd2`）
- 中文表头显示
- 序号列显示
- 分页浏览

## 开发模式运行

双击 `run_dev.bat`，或命令行执行：

```bat
run_dev.bat
```

## 编译 EXE

双击 `build_exe.bat`，或命令行执行：

```bat
build_exe.bat
```

输出文件：

- `dist\FeatherViewer\FeatherViewer.exe`

## 直接命令行运行（可选）

```bat
.venv\Scripts\python.exe app.py --file D:\data\1m_2026-2030.feather
```
