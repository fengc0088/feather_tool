@echo off
setlocal enabledelayedexpansion
chcp 65001 >nul 2>&1

REM ========================================
REM K线数据下载 - 虚拟环境与依赖安装（智能切换下载源）
REM ========================================
REM 【功能说明】自动检测/创建虚拟环境，安装 requirements.txt 中的依赖包
REM           脚本位于 虚拟环境工具 子目录；项目根目录 = main.py 所在目录
REM           支持官方 PyPI 与清华大学镜像源，失败时自动切换
REM ========================================

echo.
echo ========================================
echo K线数据下载 - 虚拟环境与依赖安装
echo ========================================
echo.

REM 保存 虚拟环境工具 目录（脚本所在目录），用于调用 check_dependencies.py
set "SCRIPT_DIR=%~dp0"
cd /d "%SCRIPT_DIR%" 2>nul
if errorlevel 1 (
    cd /d "%~d0%~p0" 2>nul
    if not errorlevel 1 (
        set "SCRIPT_DIR=%~dp0"
    )
)

REM 向上跳一级到项目根目录（与 main.py、requirements.txt 同级）
REM 方法1: 尝试从当前目录向上跳一级
cd /d ".." 2>nul
set "CD_SUCCESS=0"
if errorlevel 1 (
    REM 方法2: 如果失败，尝试使用脚本目录的父目录（%~dp0已包含尾部反斜杠）
    cd /d "%~dp0\.." 2>nul
    if errorlevel 1 (
        REM 方法3: 如果还是失败，尝试使用SCRIPT_DIR的父目录
        cd /d "%SCRIPT_DIR%\.." 2>nul
        if errorlevel 1 (
            set "CD_SUCCESS=1"
        )
    )
)

REM 验证是否成功切换到项目根目录
if "%CD_SUCCESS%"=="1" (
    echo [警告] 无法切换到项目根目录，使用当前目录
    set "PROJECT_ROOT=%CD%"
) else (
    set "PROJECT_ROOT=%CD%"
)

REM 检查requirements.txt文件是否存在
set "REQ_FILE=%PROJECT_ROOT%\requirements.txt"

if not exist "%REQ_FILE%" (
    echo [错误] 未找到 requirements.txt
    echo [信息] 搜索路径: %REQ_FILE%
    echo [提示] 请确保 requirements.txt 位于项目根目录（与 main.py 同级）
    echo.
    pause
    exit /b 1
)

echo [信息] 项目根目录: %PROJECT_ROOT%
echo [信息] 找到 requirements.txt
echo.

REM 检查Python是否安装
python --version >nul 2>&1
if errorlevel 1 (
    echo [错误] 未找到 Python，请确保Python已正确安装并添加到系统PATH
    echo [提示] 可以从 https://www.python.org/downloads/ 下载安装Python
    echo.
    pause
    exit /b 1
)

REM 显示Python版本
for /f "tokens=*" %%i in ('python --version 2^>nul') do set "PYTHON_VERSION=%%i"
echo [信息] %PYTHON_VERSION%

REM 检查pip是否可用，优先尝试直接调用pip，如果失败则使用python -m pip
set "PIP_CMD=pip"
pip --version >nul 2>&1
if errorlevel 1 (
    REM 尝试使用python -m pip
    python -m pip --version >nul 2>&1
    if errorlevel 1 (
        echo [错误] 未找到 pip 命令
        echo [提示] 请确保pip已正确安装（通常随Python一起安装）
        echo [尝试] 正在尝试使用 python -m pip...
        echo.
        pause
        exit /b 1
    ) else (
        REM 使用python -m pip方式
        set "PIP_CMD=python -m pip"
        echo [信息] 使用 python -m pip 方式调用pip
    )
) else (
    REM 直接使用pip命令可用
    set "PIP_CMD=pip"
)

REM 显示pip版本
for /f "tokens=*" %%i in ('%PIP_CMD% --version 2^>nul') do set "PIP_VERSION=%%i"
echo [信息] %PIP_VERSION%
echo.

REM 设置镜像源配置
set "MIRROR_URL=https://pypi.tuna.tsinghua.edu.cn/simple"
set "MIRROR_HOST=pypi.tuna.tsinghua.edu.cn"
set "USE_MIRROR=1"

REM ========================================
REM 虚拟环境检测与激活
REM ========================================
set "IN_VENV=0"
set "VENV_PATH="
set "VENV_NAME=venv"

REM 方法1: 检查VIRTUAL_ENV环境变量
if defined VIRTUAL_ENV (
    set "IN_VENV=1"
    set "VENV_PATH=%VIRTUAL_ENV%"
    echo [信息] 虚拟环境已激活（通过VIRTUAL_ENV环境变量检测）
    echo [路径] %VIRTUAL_ENV%
    goto :venv_check_done
)

REM 方法2: 使用Python检测是否在虚拟环境
python -c "import sys; exit(0 if hasattr(sys, 'real_prefix') or (hasattr(sys, 'base_prefix') and sys.base_prefix != sys.prefix) else 1)" 2>nul
if not errorlevel 1 (
    set "IN_VENV=1"
    REM 获取Python路径并推断虚拟环境路径
    for /f "tokens=*" %%p in ('python -c "import sys; print(sys.prefix)" 2^>nul') do set "PYTHON_PREFIX=%%p"
    set "VENV_PATH=%PYTHON_PREFIX%"
    echo [信息] 虚拟环境已激活（通过Python路径检测）
    echo [路径] %VENV_PATH%
    goto :venv_check_done
)

REM 方法3: 检查CONDA环境（如果使用Conda）
if defined CONDA_DEFAULT_ENV (
    if not "%CONDA_DEFAULT_ENV%"=="base" (
        set "IN_VENV=1"
        set "VENV_PATH=%CONDA_PREFIX%"
        echo [信息] Conda环境已激活
        echo [环境] %CONDA_DEFAULT_ENV%
        echo [路径] %CONDA_PREFIX%
        goto :venv_check_done
    )
)

REM --如果不在虚拟环境，检测是否存在虚拟环境目录--
echo [信息] 未检测到虚拟环境，正在查找虚拟环境目录...

REM 检测常见的虚拟环境目录名称
set "VENV_FOUND=0"
if exist "%PROJECT_ROOT%\venv\Scripts\activate.bat" (
    set "VENV_PATH=%PROJECT_ROOT%\venv"
    set "VENV_NAME=venv"
    set "VENV_FOUND=1"
) else if exist "%PROJECT_ROOT%\.venv\Scripts\activate.bat" (
    set "VENV_PATH=%PROJECT_ROOT%\.venv"
    set "VENV_NAME=.venv"
    set "VENV_FOUND=1"
) else if exist "%PROJECT_ROOT%\env\Scripts\activate.bat" (
    set "VENV_PATH=%PROJECT_ROOT%\env"
    set "VENV_NAME=env"
    set "VENV_FOUND=1"
) else if exist "%PROJECT_ROOT%\virtualenv\Scripts\activate.bat" (
    set "VENV_PATH=%PROJECT_ROOT%\virtualenv"
    set "VENV_NAME=virtualenv"
    set "VENV_FOUND=1"
)

if %VENV_FOUND%==1 (
    echo [信息] 找到虚拟环境目录: %VENV_PATH%
    echo [执行] 正在激活虚拟环境...
    call "%VENV_PATH%\Scripts\activate.bat"
    if errorlevel 1 (
        echo [错误] 虚拟环境激活失败
        echo [提示] 将使用系统Python环境
        set "IN_VENV=0"
    ) else (
        echo [成功] 虚拟环境已激活
        if defined VIRTUAL_ENV (
            echo [路径] %VIRTUAL_ENV%
        )
        set "IN_VENV=1"
    )
) else (
    echo [信息] 未找到虚拟环境目录--
    echo [执行] 正在创建新的虚拟环境（venv）...
    python -m venv "%PROJECT_ROOT%\venv"
    if errorlevel 1 (
        echo [错误] 虚拟环境创建失败
        echo [提示] 将使用系统Python环境
        set "IN_VENV=0"
    ) else (
        echo [成功] 虚拟环境创建完成
        echo [执行] 正在激活虚拟环境...
        call "%PROJECT_ROOT%\venv\Scripts\activate.bat"
        if errorlevel 1 (
            echo [错误] 虚拟环境激活失败
            echo [提示] 将使用系统Python环境
            set "IN_VENV=0"
        ) else (
            echo [成功] 虚拟环境已激活
            if defined VIRTUAL_ENV (
                echo [路径] %VIRTUAL_ENV%
            )
            set "IN_VENV=1"
        )
    )
)

:venv_check_done
if %IN_VENV%==0 (
    echo [警告] 将使用系统Python环境安装依赖包
    echo [提示] 建议使用虚拟环境以避免污染系统Python环境
)
echo.

REM ========================================
REM 检测pip版本是否需要升级
REM ========================================
echo [步骤1] 检测pip版本状态...
echo.

REM 使用Python脚本检测pip版本
python "%SCRIPT_DIR%check_dependencies.py" --check-pip 2>nul
set "PIP_CHECK_RESULT=%ERRORLEVEL%"

if %PIP_CHECK_RESULT%==0 (
    REM 已是最新版本，跳过升级
    echo.
    echo [信息] pip已是最新版本，跳过升级步骤
    set "UPGRADE_PIP=0"
    goto :pip_upgrade_done
) else if %PIP_CHECK_RESULT%==1 (
    REM 需要升级，询问用户
    echo.
    echo [步骤1] 检测到pip有新版本可用，是否升级？
    echo [提示] 升级pip可以提高兼容性和稳定性
    
    where choice >nul 2>&1
    if errorlevel 1 (
        echo [错误] choice命令不可用，您的Windows版本可能不支持此命令
        echo [提示] 将使用默认选项（不升级）
        set "CHOICE_ERROR=2"
        goto :skip_pip_upgrade_auto
    )
    
    choice /C YN /M "请选择 (Y=是, N=否)"
    set "CHOICE_ERROR=%ERRORLEVEL%"
    
    set "UPGRADE_PIP=0"
    if errorlevel 2 (
        goto :skip_pip_upgrade
    )
    REM errorlevel 1 表示用户选择了Y，执行升级
    set "UPGRADE_PIP=1"
    goto :try_pip_upgrade_mirror
) else (
    REM 检测失败，询问用户是否升级
    echo.
    echo [警告] 无法检测pip版本状态
    echo [步骤1] 是否升级pip到最新版本？
    echo [提示] 升级pip可以提高兼容性和稳定性
    
    where choice >nul 2>&1
    if errorlevel 1 (
        echo [错误] choice命令不可用，您的Windows版本可能不支持此命令
        echo [提示] 将使用默认选项（不升级）
        set "CHOICE_ERROR=2"
        goto :skip_pip_upgrade_auto
    )
    
    choice /C YN /M "请选择 (Y=是, N=否)"
    set "CHOICE_ERROR=%ERRORLEVEL%"
    
    set "UPGRADE_PIP=0"
    if errorlevel 2 (
        goto :skip_pip_upgrade
    )
    REM errorlevel 1 表示用户选择了Y，执行升级
    set "UPGRADE_PIP=1"
    goto :try_pip_upgrade_mirror
)

:skip_pip_upgrade_auto
set "UPGRADE_PIP=0"
goto :skip_pip_upgrade

:try_pip_upgrade_mirror
if %UPGRADE_PIP%==1 (
    if %USE_MIRROR%==1 (
        echo.
        echo [执行] 正在升级pip（使用镜像源）...
        python -m pip install --upgrade pip -i %MIRROR_URL% --trusted-host %MIRROR_HOST% --quiet
        if errorlevel 1 (
            echo [警告] 使用镜像源升级pip失败，尝试使用官方源...
            set "USE_MIRROR=0"
            goto :try_pip_upgrade_mirror
        ) else (
            echo [成功] pip已升级到最新版本（使用镜像源）
        )
    ) else (
        echo.
        echo [执行] 正在升级pip（使用官方源）...
        python -m pip install --upgrade pip --quiet
        if errorlevel 1 (
            echo [警告] pip升级失败，继续使用当前版本
        ) else (
            echo [成功] pip已升级到最新版本（使用官方源）
        )
    )
)
goto :pip_upgrade_done

:skip_pip_upgrade
echo [信息] 跳过pip升级，使用当前版本

:pip_upgrade_done
echo.

REM 检测依赖包状态-----
echo [步骤2] 识别依赖包状态
echo.
REM 使用脚本目录中的check_dependencies.py
python "%SCRIPT_DIR%check_dependencies.py" "%REQ_FILE%" 2>nul
set "NEED_INSTALL=%ERRORLEVEL%"
echo.

if %NEED_INSTALL%==0 (
    echo [信息] 所有依赖包版本均符合要求，无需安装或升级
    echo.
    goto :skip_install
)

REM 询问是否升级已安装的依赖包--
echo [步骤3] 是否升级已安装的依赖包？
echo [提示] 选择"是"将升级所有已安装的包到最新版本，选择"否"只安装缺失的包

where choice >nul 2>&1
if errorlevel 1 (
    echo [错误] choice命令不可用，您的Windows版本可能不支持此命令
    echo [提示] 将使用默认选项（不升级）
    set "CHOICE_ERROR2=2"
    goto :install_without_upgrade_auto
)

choice /C YN /M "请选择 (Y=是, N=否)"
set "CHOICE_ERROR2=%ERRORLEVEL%"

set "UPGRADE_PACKAGES=0"
if errorlevel 2 goto :install_without_upgrade
REM errorlevel 1 表示用户选择了Y，执行升级
set "UPGRADE_PACKAGES=1"
REM 先尝试使用镜像源安装
set "USE_MIRROR=1"
goto :try_install_mirror

:install_without_upgrade_auto
set "UPGRADE_PACKAGES=0"
goto :install_without_upgrade

:install_without_upgrade
REM 不使用--upgrade参数，只安装缺失的包
set "UPGRADE_PACKAGES=0"
REM 先尝试使用镜像源安装
set "USE_MIRROR=1"
goto :try_install_mirror

:try_install_mirror
REM 使用镜像源安装
if %USE_MIRROR%==1 (
    if %UPGRADE_PACKAGES%==1 (
        echo.
        echo [执行] 开始安装/升级依赖包（使用镜像源，将升级已安装的包）...
        echo [执行] %PIP_CMD% install -r "%REQ_FILE%" -i %MIRROR_URL% --trusted-host %MIRROR_HOST% --upgrade
        echo.
        %PIP_CMD% install -r "%REQ_FILE%" -i %MIRROR_URL% --trusted-host %MIRROR_HOST% --upgrade
    ) else (
        echo.
        echo [执行] 开始安装依赖包（使用镜像源，不升级已安装的包）...
        echo [执行] %PIP_CMD% install -r "%REQ_FILE%" -i %MIRROR_URL% --trusted-host %MIRROR_HOST%
        echo.
        %PIP_CMD% install -r "%REQ_FILE%" -i %MIRROR_URL% --trusted-host %MIRROR_HOST%
    )
    
    if errorlevel 1 (
        echo.
        echo [警告] 使用镜像源安装失败，自动切换到官方源...
        echo.
        set "USE_MIRROR=0"
        goto :try_install_official
    ) else (
        goto :install_done
    )
)

:try_install_official
REM 使用官方源安装
if %UPGRADE_PACKAGES%==1 (
    echo [执行] 开始安装/升级依赖包（使用官方源，将升级已安装的包）...
    echo [执行] %PIP_CMD% install -r "%REQ_FILE%" --upgrade
    echo.
    %PIP_CMD% install -r "%REQ_FILE%" --upgrade
) else (
    echo [执行] 开始安装依赖包（使用官方源，不升级已安装的包）...
    echo [执行] %PIP_CMD% install -r "%REQ_FILE%"
    echo.
    %PIP_CMD% install -r "%REQ_FILE%"
)

if errorlevel 1 (
    echo.
    echo ========================================
    echo [错误] 依赖包安装失败
    echo ========================================
    echo.
    echo [提示] 已尝试以下方式：
    if %USE_MIRROR%==0 (
        echo 1. 镜像源（清华大学）- 失败
        echo 2. 官方源 - 失败
    ) else (
        echo 1. 官方源 - 失败
        echo 2. 镜像源（清华大学）- 失败
    )
    echo.
    echo [可能的原因]：
    echo 1. 网络连接问题，请检查网络设置
    echo 2. 所有pip源都暂时不可用
    echo 3. 某些包需要系统依赖或环境变量
    echo 4. Python版本不兼容
    echo.
    pause
    exit /b 1
)

:install_done
echo.
echo ========================================
echo [成功] 依赖包安装完成
if %USE_MIRROR%==1 (
    echo [信息] 使用的下载源: 镜像源（清华大学）
) else (
    echo [信息] 使用的下载源: 官方源
)
echo ========================================
echo.

REM 验证安装结果
echo [步骤3] 验证安装结果...
echo.

set "VERIFY_FAILED=0"
set "VERIFY_COUNT=0"

for /f "usebackq tokens=* delims=" %%a in ("%REQ_FILE%") do (
    set "LINE=%%a"
    
    REM 去除行首尾空格
    :trim_start
    if "!LINE:~0,1!"==" " (
        set "LINE=!LINE:~1!"
        goto :trim_start
    )
    :trim_end
    if "!LINE:~-1!"==" " (
        set "LINE=!LINE:~0,-1!"
        goto :trim_end
    )
    
    REM 跳过空行和注释行
    if "!LINE!"=="" goto :next_verify
    if "!LINE:~0,1!"=="#" goto :next_verify
    
    REM 去除行内注释（#后面的内容）
    for /f "tokens=1 delims=#" %%c in ("!LINE!") do set "CLEAN_LINE=%%c"
    
    REM 去除首尾空格
    :trim_clean_start
    if "!CLEAN_LINE:~0,1!"==" " (
        set "CLEAN_LINE=!CLEAN_LINE:~1!"
        goto :trim_clean_start
    )
    :trim_clean_end
    if "!CLEAN_LINE:~-1!"==" " (
        set "CLEAN_LINE=!CLEAN_LINE:~0,-1!"
        goto :trim_clean_end
    )
    
    if "!CLEAN_LINE!"=="" goto :next_verify
    
    REM 提取包名（查找第一个版本比较符之前的内容）
    set "PACKAGE_NAME=!CLEAN_LINE!"
    echo !CLEAN_LINE! | findstr /r "[><=~]" >nul 2>&1
    if not errorlevel 1 (
        REM 包含版本要求，提取包名
        for /f "tokens=1 delims=>=<=~" %%b in ("!CLEAN_LINE!") do set "PACKAGE_NAME=%%b"
        REM 去除包名首尾空格
        :trim_pkg_start
        if "!PACKAGE_NAME:~0,1!"==" " (
            set "PACKAGE_NAME=!PACKAGE_NAME:~1!"
            goto :trim_pkg_start
        )
        :trim_pkg_end
        if "!PACKAGE_NAME:~-1!"==" " (
            set "PACKAGE_NAME=!PACKAGE_NAME:~0,-1!"
            goto :trim_pkg_end
        )
    )
    
    if "!PACKAGE_NAME!"=="" goto :next_verify
    
    set /a VERIFY_COUNT+=1
    
    REM 检查包是否已安装
    %PIP_CMD% show !PACKAGE_NAME! >nul 2>&1
    if errorlevel 1 (
        echo [警告] !PACKAGE_NAME! 未安装或安装失败
        set "VERIFY_FAILED=1"
    ) else (
        REM 获取已安装版本
        for /f "tokens=2" %%v in ('%PIP_CMD% show !PACKAGE_NAME! 2^>nul ^| findstr /i "Version:"') do (
            echo [成功] !PACKAGE_NAME! 版本: %%v
        )
    )
    
    :next_verify
)

echo.
if %VERIFY_FAILED%==1 (
    echo [警告] 部分依赖包验证失败，请检查安装日志
) else (
    echo [成功] 共验证 %VERIFY_COUNT% 个依赖包，全部安装成功
)

:skip_install
echo.
echo ========================================
echo 脚本执行完成
echo ========================================
echo.
echo [信息] 可运行 run_快速启动.bat 或 python main.py 启动程序
echo [信息] 窗口将在30秒后自动关闭，或按任意键立即关闭
timeout /t 30 >nul 2>&1
