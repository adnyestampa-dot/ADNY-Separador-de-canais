# Build do exe:  pyinstaller --noconfirm --distpath .. separador_canais.spec
# (rodar dentro da pasta Interface; gera "..\Separador de canais\Separador de canais.exe")
import sys
from pathlib import Path

from PyInstaller.utils.hooks import collect_submodules

raiz = Path(SPECPATH).resolve()
motor = raiz.parent / "MOTOR FINAL BETA 0.01"
sys.path.insert(0, str(motor))

a = Analysis(
    [str(raiz / "app.py")],
    pathex=[str(motor)],
    datas=[
        (str(raiz / "web"), "web"),
        (str(motor / "packages" / "skills" / "fav8_plus" / "tune_profile.json"),
         "packages/skills/fav8_plus"),
    ],
    hiddenimports=collect_submodules("packages") + collect_submodules("webview"),
    excludes=["tkinter", "matplotlib", "IPython", "pytest", "PySide6", "shiboken6", "PyQt5", "PyQt6"],
    noarchive=False,
)
pyz = PYZ(a.pure)
exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="Separador de canais",
    console=False,
)
coll = COLLECT(exe, a.binaries, a.datas, name="Separador de canais")
