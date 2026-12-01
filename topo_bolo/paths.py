"""Onde ficam as pastas do programa e a pasta Downloads do usuário."""
from __future__ import annotations

import sys
from pathlib import Path


def raiz_app() -> Path:
    """Pasta do programa (ao lado do .exe quando empacotado)."""
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent.parent


def pasta_temas() -> Path:
    return raiz_app() / "temas"


def pasta_fontes() -> Path:
    return raiz_app() / "fontes"


def pasta_downloads() -> Path:
    """Pasta Downloads do usuário.

    No Windows pergunta ao sistema (a pasta pode estar redirecionada, por exemplo para o
    OneDrive). Se algo falhar, usa ~/Downloads.
    """
    if sys.platform == "win32":
        try:
            import ctypes
            import uuid
            from ctypes import wintypes

            class _GUID(ctypes.Structure):
                _fields_ = [
                    ("Data1", wintypes.DWORD),
                    ("Data2", wintypes.WORD),
                    ("Data3", wintypes.WORD),
                    ("Data4", ctypes.c_ubyte * 8),
                ]

            u = uuid.UUID("{374DE290-123F-4565-9164-39C4925E467B}")  # FOLDERID_Downloads
            guid = _GUID(u.time_low, u.time_mid, u.time_hi_version, (ctypes.c_ubyte * 8)(*u.bytes[8:]))
            ptr = ctypes.c_wchar_p()
            res = ctypes.windll.shell32.SHGetKnownFolderPath(ctypes.byref(guid), 0, None, ctypes.byref(ptr))
            if res == 0 and ptr.value:
                caminho = Path(ptr.value)
                ctypes.windll.ole32.CoTaskMemFree(ptr)
                return caminho
        except Exception:
            pass
    return Path.home() / "Downloads"
