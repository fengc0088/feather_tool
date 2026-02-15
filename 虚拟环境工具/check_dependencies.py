#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
【功能说明】依赖包版本检测、pip版本检测和虚拟环境检测脚本
用于检测requirements.txt中列出的依赖包的安装状态和版本匹配情况
同时支持检测pip版本是否需要升级，以及检测虚拟环境状态
【参数说明】
  - 无参数或 --check-pip 或 -p: 检测pip版本
  - --check-venv 或 -v: 检测虚拟环境（静默模式，只输出路径）
  - requirements.txt文件路径: 检测依赖包版本
【返回值说明】
  - pip检测: 0-已是最新版本，1-需要升级，2-检测失败
  - 虚拟环境检测: 0-在虚拟环境中，1-不在虚拟环境中
  - 依赖检测: 返回不匹配的依赖包数量
"""

import sys
import os
import re
import json
import urllib.request
import urllib.error

# 尝试导入packaging库，如果不存在则使用简化版本比较
try:
    from packaging import version
    from packaging.specifiers import SpecifierSet
    HAS_PACKAGING = True
except ImportError:
    HAS_PACKAGING = False

# ========================================
# 虚拟环境检测相关函数
# ========================================

def is_in_virtualenv():
    """
    【功能说明】检测当前是否处于虚拟环境中
    【返回值说明】(是否在虚拟环境中, 环境路径, 环境名称)
    """
    # 方法1: 检查sys.prefix和sys.base_prefix（Python 3.3+标准方法）
    # 在虚拟环境中，sys.prefix会指向虚拟环境目录，而sys.base_prefix指向系统Python目录
    in_venv = sys.prefix != sys.base_prefix
    
    # 方法2: 检查VIRTUAL_ENV环境变量（更可靠的方法）
    venv_path = os.environ.get('VIRTUAL_ENV', '')
    
    # 如果VIRTUAL_ENV存在，说明在虚拟环境中
    if venv_path:
        in_venv = True
        venv_name = os.path.basename(venv_path)
    else:
        # 如果VIRTUAL_ENV不存在，但sys.prefix != sys.base_prefix，也可能在虚拟环境中
        if in_venv:
            venv_name = os.path.basename(sys.prefix)
        else:
            venv_name = None
    
    # 获取环境路径
    if in_venv:
        env_path = venv_path if venv_path else sys.prefix
    else:
        env_path = sys.prefix  # 系统Python路径
    
    return in_venv, env_path, venv_name

def check_venv(quiet=False):
    """
    【功能说明】检测虚拟环境状态
    【参数说明】quiet: bool - 静默模式，只输出路径，默认False显示详细信息
    【返回值说明】返回码：0-在虚拟环境中，1-不在虚拟环境中
    """
    in_venv, env_path, env_name = is_in_virtualenv()
    
    if quiet:
        # 静默模式：只输出路径（用于bat脚本调用）
        if in_venv:
            # 确保输出使用UTF-8编码，避免乱码
            import sys
            if sys.stdout.encoding != 'utf-8':
                sys.stdout.reconfigure(encoding='utf-8')
            print(env_path, flush=True)
            return 0
        else:
            return 1
    else:
        # 详细模式：显示完整信息
        print("=" * 80)
        print("🐍 Python虚拟环境检测")
        print("=" * 80)
        print()
        
        # 显示虚拟环境状态
        if in_venv:
            print("✅ 当前处于虚拟环境中")
            print(f"   环境名称: {env_name}")
            print(f"   环境路径: {env_path}")
        else:
            print("❌ 当前不在虚拟环境中（使用系统Python）")
            print(f"   Python路径: {env_path}")
        
        print()
        print("-" * 80)
        print("📋 Python环境详细信息：")
        print("-" * 80)
        print(f"   Python版本: {sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}")
        print(f"   Python可执行文件: {sys.executable}")
        print(f"   sys.prefix: {sys.prefix}")
        print(f"   sys.base_prefix: {sys.base_prefix}")
        
        if hasattr(sys, 'real_prefix'):
            print(f"   sys.real_prefix: {sys.real_prefix} (旧版virtualenv)")
        
        # 检查VIRTUAL_ENV环境变量
        virtual_env = os.environ.get('VIRTUAL_ENV', '')
        if virtual_env:
            print(f"   VIRTUAL_ENV环境变量: {virtual_env}")
        else:
            print(f"   VIRTUAL_ENV环境变量: 未设置")
        
        print()
        print("=" * 80)
        
        # 返回退出码：0表示在虚拟环境中，1表示不在
        return 0 if in_venv else 1

# ========================================
# pip版本检测相关函数
# ========================================

def get_current_pip_version():
    """
    【功能说明】获取当前安装的pip版本
    【返回值说明】版本字符串，如"24.0"，失败返回None
    """
    try:
        import subprocess
        # 尝试使用pip --version获取版本
        result = subprocess.run(
            ['pip', '--version'],
            capture_output=True,
            text=True,
            timeout=5
        )
        if result.returncode == 0:
            # pip --version输出格式: pip 24.0 from /path/to/pip (python 3.x)
            match = re.search(r'pip\s+([\d.]+)', result.stdout)
            if match:
                return match.group(1)
    except Exception:
        pass
    
    try:
        # 备用方法：使用python -m pip
        import subprocess
        result = subprocess.run(
            [sys.executable, '-m', 'pip', '--version'],
            capture_output=True,
            text=True,
            timeout=5
        )
        if result.returncode == 0:
            match = re.search(r'pip\s+([\d.]+)', result.stdout)
            if match:
                return match.group(1)
    except Exception:
        pass
    
    try:
        # 方法3：直接从pip模块获取
        import pip
        if hasattr(pip, '__version__'):
            return pip.__version__
    except Exception:
        pass
    
    return None

def get_latest_pip_version(use_mirror=False):
    """
    【功能说明】从PyPI或镜像源获取pip的最新版本
    【参数说明】use_mirror: bool - 是否使用镜像源，默认False使用官方源
    【返回值说明】版本字符串，如"24.0"，失败返回None
    """
    try:
        if use_mirror:
            # 使用清华大学镜像源
            url = "https://pypi.tuna.tsinghua.edu.cn/pypi/pip/json"
        else:
            # 使用官方PyPI
            url = "https://pypi.org/pypi/pip/json"
        
        # 设置超时和请求头
        req = urllib.request.Request(url)
        req.add_header('User-Agent', 'pip-version-checker/1.0')
        
        with urllib.request.urlopen(req, timeout=10) as response:
            data = json.loads(response.read().decode('utf-8'))
            # 从返回的JSON中提取最新版本
            latest_version = data.get('info', {}).get('version')
            return latest_version
    except urllib.error.URLError:
        # 如果镜像源失败，尝试官方源
        if use_mirror:
            return get_latest_pip_version(use_mirror=False)
        return None
    except Exception:
        return None

def compare_versions(v1, v2):
    """
    【功能说明】比较两个版本号
    【参数说明】v1: str - 版本1；v2: str - 版本2
    【返回值说明】-1表示v1<v2，0表示v1==v2，1表示v1>v2
    """
    try:
        # 尝试使用packaging库进行精确比较
        from packaging import version
        v1_parsed = version.parse(v1)
        v2_parsed = version.parse(v2)
        if v1_parsed < v2_parsed:
            return -1
        elif v1_parsed > v2_parsed:
            return 1
        else:
            return 0
    except ImportError:
        # 如果没有packaging库，使用简单比较
        def normalize_version(v):
            # 将版本字符串转换为可比较的元组
            parts = []
            for part in re.split(r'[.-]', v):
                try:
                    parts.append(int(part))
                except ValueError:
                    parts.append(part)
            return tuple(parts)
        
        try:
            n1 = normalize_version(v1)
            n2 = normalize_version(v2)
            if n1 < n2:
                return -1
            elif n1 > n2:
                return 1
            else:
                return 0
        except Exception:
            # 如果解析失败，使用字符串比较
            if v1 < v2:
                return -1
            elif v1 > v2:
                return 1
            else:
                return 0

def check_pip_version():
    """
    【功能说明】检测pip版本并输出结果
    【返回值说明】返回码：0-已是最新版本，1-需要升级，2-检测失败
    """
    # 获取当前版本
    current_version = get_current_pip_version()
    if current_version is None:
        print("[错误] 无法获取当前pip版本", file=sys.stderr)
        return 2
    
    print(f"[信息] 当前pip版本: {current_version}")
    
    # 获取最新版本（先尝试镜像源）
    latest_version = get_latest_pip_version(use_mirror=True)
    if latest_version is None:
        print("[警告] 无法从PyPI获取最新版本信息", file=sys.stderr)
        return 2
    
    print(f"[信息] PyPI最新版本: {latest_version}")
    
    # 比较版本
    cmp_result = compare_versions(current_version, latest_version)
    if cmp_result < 0:
        # 当前版本低于最新版本
        print(f"[提示] pip可以升级: {current_version} -> {latest_version}")
        return 1
    elif cmp_result == 0:
        # 已是最新版本
        print("[信息] pip已是最新版本，无需升级")
        return 0
    else:
        # 当前版本高于最新版本（理论上不应该发生，但处理一下）
        print(f"[信息] 当前版本 {current_version} 高于PyPI版本 {latest_version}（可能是开发版本）")
        return 0

# ========================================
# 依赖包检测相关函数
# ========================================

def parse_requirement_line(line):
    """
    【功能说明】解析requirements.txt中的一行
    【参数说明】line: str - requirements.txt中的一行
    【返回值说明】(包名, 版本要求字符串, 原始行) 或 None
    """
    # 去除行首尾空格和注释
    line = line.strip()
    if not line or line.startswith('#'):
        return None
    
    # 去除行内注释
    if '#' in line:
        line = line[:line.index('#')].strip()
    
    if not line:
        return None
    
    # 解析包名和版本要求
    # 支持格式: package, package>=1.0.0, package==1.0.0, package>=1.0.0,<2.0.0等
    match = re.match(r'^([a-zA-Z0-9_-]+[a-zA-Z0-9_.-]*)(.*)$', line)
    if not match:
        return None
    
    package_name = match.group(1)
    version_spec = match.group(2).strip()
    
    return (package_name, version_spec, line)

def get_installed_version(package_name):
    """
    【功能说明】获取已安装包的版本
    【参数说明】package_name: str - 包名
    【返回值说明】版本字符串或None
    """
    try:
        import importlib.metadata
        try:
            dist = importlib.metadata.distribution(package_name)
            return dist.version
        except importlib.metadata.PackageNotFoundError:
            return None
    except ImportError:
        # Python < 3.8，使用pkg_resources
        try:
            import pkg_resources
            dist = pkg_resources.get_distribution(package_name)
            return dist.version
        except (pkg_resources.DistributionNotFound, ImportError):
            return None

def compare_versions_simple(v1, v2):
    """
    【功能说明】简单版本比较函数（不使用packaging库）
    【参数说明】v1: str - 版本1；v2: str - 版本2
    【返回值说明】-1 if v1 < v2, 0 if v1 == v2, 1 if v1 > v2
    """
    def normalize_version(v):
        # 将版本字符串转换为可比较的元组
        parts = []
        for part in re.split(r'[.-]', v):
            try:
                parts.append(int(part))
            except ValueError:
                parts.append(part)
        return tuple(parts)
    
    try:
        n1 = normalize_version(v1)
        n2 = normalize_version(v2)
        if n1 < n2:
            return -1
        elif n1 > n2:
            return 1
        else:
            return 0
    except:
        # 如果解析失败，使用字符串比较
        if v1 < v2:
            return -1
        elif v1 > v2:
            return 1
        else:
            return 0

def check_version_match(installed_version, requirement_spec):
    """
    【功能说明】检查已安装版本是否满足要求
    【参数说明】installed_version: str - 已安装版本；requirement_spec: str - 版本要求
    【返回值说明】(是否匹配, 状态描述)
    """
    if installed_version is None:
        return (False, "未安装")
    
    if not requirement_spec:
        # 没有版本要求，只要安装了就匹配
        return (True, "已安装")
    
    try:
        if HAS_PACKAGING:
            # 使用packaging库进行精确比较
            spec = SpecifierSet(requirement_spec)
            installed_ver = version.parse(installed_version)
            
            if installed_ver in spec:
                # 检查是否是精确匹配
                if '==' in requirement_spec:
                    return (True, "匹配")
                # 检查是否是范围匹配
                elif ',' in requirement_spec:
                    return (True, "匹配（兼容区间）")
                elif '~=' in requirement_spec:
                    return (True, "匹配（兼容小版本）")
                else:
                    return (True, "匹配")
            else:
                # 不匹配，判断是过低还是过高
                if '>=' in requirement_spec or '>' in requirement_spec:
                    min_version = re.search(r'>=?([0-9.]+)', requirement_spec)
                    if min_version:
                        min_ver_str = min_version.group(1)
                        try:
                            min_ver = version.parse(min_ver_str)
                            if installed_ver < min_ver:
                                return (False, "不匹配（版本过低）")
                            else:
                                return (False, "不匹配（版本过高）")
                        except:
                            pass
                
                return (False, "不匹配")
        else:
            # 使用简化版本比较
            # 处理 >= 要求
            if '>=' in requirement_spec:
                match = re.search(r'>=([0-9.]+)', requirement_spec)
                if match:
                    min_ver = match.group(1)
                    cmp_result = compare_versions_simple(installed_version, min_ver)
                    if cmp_result >= 0:
                        if '==' in requirement_spec or ',' in requirement_spec:
                            return (True, "匹配（兼容区间）")
                        else:
                            return (True, "匹配")
                    else:
                        return (False, "不匹配（版本过低）")
            
            # 处理 == 要求
            elif '==' in requirement_spec:
                match = re.search(r'==([0-9.]+)', requirement_spec)
                if match:
                    req_ver = match.group(1)
                    if compare_versions_simple(installed_version, req_ver) == 0:
                        return (True, "匹配")
                    else:
                        return (False, "不匹配")
            
            # 其他情况，简单返回匹配（已安装）
            return (True, "已安装")
    except Exception:
        # 版本解析失败，返回不匹配
        return (False, "版本解析失败")

def format_table_row(index, package_name, installed_version, requirement_spec, status, status_desc):
    """
    【功能说明】格式化表格行
    【参数说明】index: int - 序号；package_name: str - 包名；installed_version: str - 已安装版本；
                requirement_spec: str - 版本要求；status: bool - 是否匹配；status_desc: str - 状态描述
    【返回值说明】格式化后的表格行字符串
    """
    installed_ver_str = installed_version if installed_version else "未安装"
    req_spec_str = requirement_spec if requirement_spec else "无要求"
    
    # 状态图标
    if "匹配" in status_desc or "已安装" in status_desc:
        status_icon = "✅"
    else:
        status_icon = "❌"
    
    # 格式化行
    row = f"│ {index:<4} │ {package_name:<20} │ {installed_ver_str:<15} │ {req_spec_str:<20} │ {status_icon} {status_desc:<18} │"
    return row

def check_dependencies(req_file):
    """
    【功能说明】检测requirements.txt中的依赖包版本
    【参数说明】req_file: str - requirements.txt文件路径
    【返回值说明】返回不匹配的依赖包数量
    """
    if not os.path.exists(req_file):
        print(f"错误: 文件不存在: {req_file}")
        sys.exit(1)
    
    # 读取requirements.txt
    packages = []
    with open(req_file, 'r', encoding='utf-8') as f:
        for line in f:
            result = parse_requirement_line(line)
            if result:
                packages.append(result)
    
    if not packages:
        print("未找到任何依赖包")
        sys.exit(0)
    
    # 检测每个包
    results = []
    for package_name, requirement_spec, original_line in packages:
        installed_version = get_installed_version(package_name)
        is_match, status_desc = check_version_match(installed_version, requirement_spec)
        results.append({
            'package': package_name,
            'installed': installed_version,
            'requirement': requirement_spec,
            'match': is_match,
            'status': status_desc
        })
    
    # 确定环境名称
    venv_path = os.environ.get('VIRTUAL_ENV', '')
    if venv_path:
        env_name = os.path.basename(venv_path)
    else:
        env_name = "系统环境"
    
    # 输出表格
    print("=" * 100)
    print(f"🔍 依赖版本检测明细（激活环境：{env_name}）")
    print("=" * 100)
    print("┌─────┬──────────────────────┬─────────────────┬──────────────────────┬──────────────────────┐")
    print("│ 序号 │ 包名                 │ 当前版本        │ 要求版本约束         │ 状态 & 补充提示      │")
    print("├─────┼──────────────────────┼─────────────────┼──────────────────────┼──────────────────────┤")
    
    # 先输出匹配的，再输出不匹配的
    sorted_results = sorted(results, key=lambda x: (not x['match'], x['package']))
    
    for index, result in enumerate(sorted_results, 1):
        row = format_table_row(
            index,
            result['package'],
            result['installed'],
            result['requirement'],
            result['match'],
            result['status']
        )
        print(row)
    
    print("└─────┴──────────────────────┴─────────────────┴──────────────────────┴──────────────────────┘")
    
    # 统计汇总
    total = len(results)
    matched = sum(1 for r in results if r['match'])
    not_matched = total - matched
    not_installed = sum(1 for r in results if r['installed'] is None)
    
    print()
    print("📊 检测汇总：")
    print(f"   • 总依赖数：{total}")
    print(f"   • 匹配数：{matched}")
    print(f"   • 不匹配数：{not_matched}")
    print(f"   • 未安装数：{not_installed}")
    
    # 返回需要安装的数量
    return not_matched

# ========================================
# 主函数
# ========================================

def main():
    """
    【功能说明】主函数，根据命令行参数决定执行pip检测、虚拟环境检测还是依赖检测
    【返回值说明】根据功能返回相应的退出码
    """
    # 判断执行哪个功能
    if len(sys.argv) == 1:
        # 无参数，检测pip版本
        exit_code = check_pip_version()
        sys.exit(exit_code)
    elif len(sys.argv) == 2:
        arg = sys.argv[1]
        if arg in ['--check-pip', '-p']:
            # 检测pip版本
            exit_code = check_pip_version()
            sys.exit(exit_code)
        elif arg in ['--check-venv', '-v']:
            # 检测虚拟环境（静默模式，只输出路径）
            exit_code = check_venv(quiet=True)
            sys.exit(exit_code)
        else:
            # 第一个参数是文件路径，检测依赖包版本
            req_file = arg
            not_matched = check_dependencies(req_file)
            sys.exit(not_matched)
    else:
        # 多个参数，可能是错误用法
        print("错误: 参数过多")
        sys.exit(1)

if __name__ == '__main__':
    main()
