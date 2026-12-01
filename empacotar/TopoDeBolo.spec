# -*- mode: python ; coding: utf-8 -*-
# Receita do PyInstaller (modo pasta). Rode pelo construir.bat, na pasta do projeto.
from PyInstaller.utils.hooks import collect_submodules

RAIZ = SPECPATH + "/.."          # pasta do projeto (este arquivo fica em empacotar/)

# fontTools carrega as tabelas das fontes sob demanda; sem isto o programa não leria os nomes das fontes.
ocultos = collect_submodules("fontTools.ttLib") + collect_submodules("fontTools.varLib")

# módulos grandes que o programa não usa (deixam a pasta menor)
excluir = ["tkinter", "matplotlib", "scipy", "pandas", "lxml", "yaml", "IPython", "pytest", "shapely",
           "PySide6.QtWebEngineCore", "PySide6.QtWebEngineWidgets", "PySide6.QtWebEngineQuick",
           "PySide6.QtQml", "PySide6.QtQuick", "PySide6.Qt3DCore", "PySide6.QtMultimedia",
           "PySide6.QtCharts", "PySide6.QtDataVisualization", "PySide6.QtPdf", "PySide6.QtSql",
           "PySide6.QtNetwork", "PySide6.QtBluetooth", "PySide6.QtSensors", "PySide6.QtSvg",
           "PySide6.QtOpenGL", "PySide6.QtDesigner", "PySide6.QtHelp", "PySide6.QtTest"]

a = Analysis(
    [RAIZ + "/app.py"],
    pathex=[RAIZ],
    binaries=[],
    datas=[],                    # temas, fontes e config.json ficam FORA do programa (ao lado dele)
    hiddenimports=ocultos,
    hookspath=[],
    runtime_hooks=[],
    excludes=excluir,
    noarchive=False,
)
pyz = PYZ(a.pure)
exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,       # modo pasta
    name="TopoDeBolo",
    console=False,               # sem a janela preta
    icon=RAIZ + "/empacotar/icone.ico",
    upx=False,                   # UPX aumenta alarmes falsos de antivírus
)
coll = COLLECT(exe, a.binaries, a.datas, strip=False, upx=False, name="TopoDeBolo")
