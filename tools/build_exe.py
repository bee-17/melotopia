# Melotopia. © 2026 bee-17. Todos los derechos reservados.
"""Crea dist/Melotopia.exe con PyInstaller."""
import sys
import tempfile
from pathlib import Path

import PyInstaller.__main__

ROOT = Path(__file__).parents[1]
TARGET = sys.argv[1] if len(sys.argv) > 1 else ROOT / 'dist'
VERSION = (1, 1, 0, 0)
INFO = f"""VSVersionInfo(ffi=FixedFileInfo(filevers={VERSION}, prodvers={VERSION}), kids=[
StringFileInfo([StringTable('0C0A04B0', [StringStruct('CompanyName', 'bee-17'),
StringStruct('FileDescription', 'Melotopia'), StringStruct('ProductName', 'Melotopia'),
StringStruct('LegalCopyright', '© 2026 bee-17. Todos los derechos reservados.'),
StringStruct('ProductVersion', '1.1.0'), StringStruct('FileVersion', '1.1.0')])]),
VarFileInfo([VarStruct('Translation', [0x0C0A, 0x04B0])])])"""

with tempfile.TemporaryDirectory() as work:
    version = Path(work) / "version.txt"
    version.write_text(INFO, encoding="utf-8")
    data = [(ROOT / "web", "web"), (ROOT / "songs", "songs"), (ROOT / "LICENSE", "."),
            (ROOT / "melotopia" / "instruments", "melotopia/instruments")]
    PyInstaller.__main__.run([
        str(ROOT / "app.py"), "--name=Melotopia", "--onefile", "--windowed", "--noconfirm", "--noupx",
        "--log-level=WARN", f"--icon={ROOT / 'web' / 'icon.ico'}", f"--version-file={version}",
        f"--distpath={TARGET}", f"--workpath={work}", f"--specpath={work}",
        *[f"--add-data={source};{target}" for source, target in data]])
