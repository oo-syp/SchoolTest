# -*- mode: python ; coding: utf-8 -*-
# Сборка SchoolTest в один exe-файл: pyinstaller SchoolTest.spec
# Для поддержки Windows 7 собирайте на Python 3.8.10 (32-бит) и PyInstaller 5.13.2.

block_cipher = None

a = Analysis(
    ['run_server.py'],
    pathex=['.'],
    binaries=[],
    datas=[('schooltest/static', 'static')],
    hiddenimports=['schooltest.refs', 'schooltest.api_refs', 'schooltest.updsign', 'schooltest.release_key', 'schooltest.tray', 'schooltest.api_admin','schooltest.api_classes','schooltest.api_tests','schooltest.api_runs','schooltest.api_student','schooltest.api_io','schooltest.sgbridge','schooltest.api_years','schooltest.api_code','schooltest.api_psy','schooltest.judge','schooltest.psy','schooltest.psy_more','schooltest.psy_socio','schooltest.psy_shtur','schooltest.shtur_data','schooltest.api_net','schooltest.blitz','schooltest.api_dynamics','schooltest.peer','schooltest.mediafix','schooltest.mathexpr','schooltest.cert','schooltest.winservice','schooltest.pcname','schooltest.survey_templates','schooltest.psy_174',
                   # модули для решений учеников на встроенном Python
                   'math','cmath','decimal','fractions','random','statistics','itertools','functools','operator','collections','heapq',
                   'bisect','array','string','re','datetime','calendar','copy','queue','typing','dataclasses','enum','textwrap','time'],
    hookspath=[],
    runtime_hooks=[],
    excludes=['numpy', 'pandas', 'matplotlib', 'PIL', 'pytest'],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)
pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.zipfiles,
    a.datas,
    [],
    name='SchoolTest',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,            # UPX часто вызывает ложные срабатывания антивирусов
    runtime_tmpdir=None,
    console=False,        # окно управления сервером (tkinter), без консоли
    icon='schooltest/static/icon.ico',
    version='version_info.txt',
)
