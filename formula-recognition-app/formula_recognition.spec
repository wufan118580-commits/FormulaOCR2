# -*- mode: python ; coding: utf-8 -*-

import os
import sys
from PyInstaller.utils.hooks import collect_submodules, collect_data_files

# 添加当前目录到路径
sys.setrecursionlimit(5000)

# 项目根目录
project_root = os.path.dirname(os.path.abspath(__file__))

# 应用信息
app_name = 'FormulaRecognition'
main_script = 'main.py'
icon_file = os.path.join(project_root, 'resources', 'icon.ico') if os.path.exists(os.path.join(project_root, 'resources', 'icon.ico')) else None

# 数据文件（资源）
datas = []

# 添加resources目录下的所有文件
resources_dir = os.path.join(project_root, 'resources')
if os.path.exists(resources_dir):
    for root, dirs, files in os.walk(resources_dir):
        for file in files:
            src = os.path.join(root, file)
            # 计算相对于resources_dir的相对路径
            rel_path = os.path.relpath(root, resources_dir)
            if rel_path == '.':
                dest = 'resources'
            else:
                dest = os.path.join('resources', rel_path)
            datas.append((src, dest))

# 添加配置文件
config_files = ['config.py']
for cf in config_files:
    if os.path.exists(os.path.join(project_root, cf)):
        datas.append((os.path.join(project_root, cf), '.'))

# 隐藏导入
hiddenimports = [
    'PyQt6',
    'PyQt6.QtCore',
    'PyQt6.QtGui',
    'PyQt6.QtWidgets',
    'PyQt6.QtWebEngineWidgets',
    'PyQt6.QtWebEngineCore',
    'PyQt6.QtWebEngine',
    'PyQt6.QtNetwork',
    'PyQt6.QtPrintSupport',
    'PyQt6.sip',
    # 其他依赖
    'pynput',
    'pynput.mouse',
    'pynput.keyboard',
    'screeninfo',
    'latex2sympy2',
    'numpy',
    'numpy.core._dtype_ctypes',
    'requests',
    'urllib3',
    'urllib3.util',
    'PIL',
    'PIL.Image',
    'PIL.ImageGrab',
    'PIL.ImageFile',
    'PIL.ImageOps',
    'pkg_resources.py2_warn',
]

# 二进制文件排除
excludes = [
    'tkinter',
    'matplotlib',
    'scipy',
    'sympy',
    'notebook',
    'jupyter',
    'IPython',
    'PySide2',
    'PySide6',
    'PyQt5',
]

# 运行时钩子（PyQt6 WebEngine需要）
def get_hook_dirs():
    return []

# a = Analysis对象
a = Analysis(
    [main_script],
    pathex=[project_root],
    binaries=[],
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=excludes,
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=None,
    noarchive=False,
)

# pyz = PYZ对象（打包Python字节码）
pyz = PYZ(a.pure, a.zipped_data, cipher=None)

# exe = EXE对象
exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.zipfiles,
    a.datas,
    [],
    name=app_name,
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,  # 不显示控制台窗口
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=icon_file,  # 图标文件
)

# 如果需要单文件，则只生成exe；否则生成目录
coll = COLLECT(
    exe,
    a.binaries,
    a.zipfiles,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name=app_name,
)

# 如果需要单文件模式，注释掉上面的COLLECT，取消下面注释
# 注意：单文件模式对于WebEngine可能有问题，建议先尝试目录模式
"""
# 单文件模式
exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name=app_name,
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=icon_file,
)
"""