"""Garante que o modo OFFICIAL está trancado sem autorização explícita."""
from __future__ import annotations

import importlib

import pytest


def _reload_client(monkeypatch, **env):
    for k in ("BFA_MODE", "BFA_OFFICIAL_AUTHORIZED", "BFA_CLIENT_ID", "BFA_CLIENT_SECRET"):
        monkeypatch.delenv(k, raising=False)
    for k, v in env.items():
        monkeypatch.setenv(k, v)
    import bfa_client
    return importlib.reload(bfa_client)


def test_default_is_mock(monkeypatch):
    client = _reload_client(monkeypatch)
    assert client.CLIENT_MODE == "mock"


def test_official_without_authorization_fails(monkeypatch):
    with pytest.raises(RuntimeError, match="BFA_OFFICIAL_AUTHORIZED"):
        _reload_client(monkeypatch, BFA_MODE="official")


def test_official_without_credentials_fails(monkeypatch):
    with pytest.raises(RuntimeError, match="BFA_CLIENT_ID"):
        _reload_client(monkeypatch, BFA_MODE="official", BFA_OFFICIAL_AUTHORIZED="true")


def test_official_with_auth_and_creds_loads(monkeypatch):
    client = _reload_client(monkeypatch,
                            BFA_MODE="official",
                            BFA_OFFICIAL_AUTHORIZED="true",
                            BFA_CLIENT_ID="test_id",
                            BFA_CLIENT_SECRET="test_secret")
    assert client.CLIENT_MODE == "official"


def test_unknown_mode_rejected(monkeypatch):
    with pytest.raises(RuntimeError, match="BFA_MODE inválido"):
        _reload_client(monkeypatch, BFA_MODE="wild")


def teardown_module(_mod):
    """Garante que, no fim dos testes, o módulo volta ao estado mock."""
    import os
    for k in ("BFA_MODE", "BFA_OFFICIAL_AUTHORIZED", "BFA_CLIENT_ID", "BFA_CLIENT_SECRET"):
        os.environ.pop(k, None)
    import importlib

    import bfa_client
    importlib.reload(bfa_client)
