# -*- mode: python ; coding: utf-8 -*-
"""
PyInstaller .spec file – AION 2 Ultimate Assistant Suite
Đóng gói thành AION2_Suite.exe (one-file, no console, với icon)
"""

block_cipher = None

a = Analysis(
    ['main_gui.py'],
    pathex=['.'],
    binaries=[],
    datas=[
        # Đưa thư mục backend vào
        ('backend', 'backend'),
        # Đưa assets vào (icon, fonts, …) khi có
        # ('assets', 'assets'),
    ],
    hiddenimports=[
        # customtkinter cần import ẩn
        'customtkinter',
        'PIL',
        'PIL._tkinter_finder',
        # Win32
        'win32api',
        'win32con',
        'win32gui',
        'pywintypes',
        # Backend modules
        'backend.cdn_updater',
        'backend.auto_potion',
        'backend.dps_meter',
        'backend.license_manager',
        'backend.locres_tool',
        'backend.multi_session',
        'backend.patcher',
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[
        'matplotlib', 'numpy', 'pandas', 'scipy',
        'PyQt5', 'PyQt6', 'PySide2', 'PySide6',
    ],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

# ── ONE-FILE EXE ──────────────────────────────────────────────────────────────
exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.zipfiles,
    a.datas,
    [],
    name='AION2_Suite',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,               # Nén UPX để giảm kích thước file
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,           # Không hiện cửa sổ console đen
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    # icon='assets/icon.ico',   # Bỏ comment khi có file icon
    version='version_info.txt',
)
