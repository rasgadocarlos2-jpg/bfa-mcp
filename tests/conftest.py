"""Isolamento do storage: cada teste usa uma BD temporária."""
from __future__ import annotations

from pathlib import Path

import pytest


@pytest.fixture(autouse=True)
def isolated_state_dir(tmp_path: Path, monkeypatch):
    """Redirecciona ~/.bfa-mcp/ para pasta temporária por teste."""
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("USERPROFILE", str(tmp_path))  # Windows
    # Forçar re-import do módulo storage para apanhar o novo home
    import importlib

    import storage
    importlib.reload(storage)
    return tmp_path
