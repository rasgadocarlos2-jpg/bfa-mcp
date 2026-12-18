"""Loader do preçário BFA (externalizado em JSON).

Separa os dados (taxas BNA, comissões v71, câmbios, produtos) do código Python.
Única fonte de verdade: `config/tariff_v71.json`. Em Fase 1, a manutenção do
preçário sob SLA consiste em editar este ficheiro — nenhuma linha de código
muda quando o BNA altera taxas ou o BFA publica v72.

Caminho do ficheiro: `BFA_TARIFF_PATH` (default `config/tariff_v71.json`
relativo à raiz do repositório).
"""
from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

_REPO_ROOT = Path(__file__).resolve().parent
_DEFAULT_PATH = _REPO_ROOT / "config" / "tariff_v71.json"


def _load() -> dict[str, Any]:
    path = Path(os.getenv("BFA_TARIFF_PATH", str(_DEFAULT_PATH)))
    if not path.is_absolute():
        path = _REPO_ROOT / path
    if not path.exists():
        raise FileNotFoundError(
            f"Preçário não encontrado em {path}. "
            "Define BFA_TARIFF_PATH ou garante que config/tariff_v71.json existe."
        )
    with path.open(encoding="utf-8") as fh:
        data = json.load(fh)
    _validate(data)
    return data


def _validate(data: dict[str, Any]) -> None:
    required_top = {
        "version", "effective_from", "macro", "fees", "fx_rates",
        "savings_products", "term_deposit_products",
        "credit_products", "securities_products",
    }
    missing = required_top - set(data)
    if missing:
        raise ValueError(f"Preçário inválido: faltam chaves {sorted(missing)}.")
    required_macro = {"taxa_bna_pct", "inflacao_anual_pct", "iac_pct_aoa",
                      "iac_pct_usd", "max_effort_pct", "iac_pct_savings_aoa",
                      "fx_stamp_duty_pct"}
    missing_macro = required_macro - set(data["macro"])
    if missing_macro:
        raise ValueError(f"Preçário inválido: faltam chaves macro {sorted(missing_macro)}.")
    for key in ("savings_products", "term_deposit_products",
                "credit_products", "securities_products"):
        if not isinstance(data[key], list) or not data[key]:
            raise ValueError(f"Preçário inválido: {key} deve ser lista não vazia.")


_TARIFF = _load()

VERSION: str = _TARIFF["version"]
EFFECTIVE_FROM: str = _TARIFF["effective_from"]
SOURCE: str = _TARIFF.get("source", "")
SOURCE_URL: str = _TARIFF.get("source_url", "")

_macro = _TARIFF["macro"]
TAXA_BNA_PCT: float = float(_macro["taxa_bna_pct"])
INFLACAO_ANUAL_PCT: float = float(_macro["inflacao_anual_pct"])
IAC_PCT_AOA: int = int(_macro["iac_pct_aoa"])
IAC_PCT_USD: int = int(_macro["iac_pct_usd"])
IAC_PCT_SAVINGS_AOA: int = int(_macro["iac_pct_savings_aoa"])
FX_STAMP_DUTY_PCT: float = float(_macro["fx_stamp_duty_pct"])
MAX_EFFORT_PCT: int = int(_macro["max_effort_pct"])

FEES: dict[str, dict[str, Any]] = dict(_TARIFF["fees"])
FX_RATES: dict[str, dict[str, Any]] = dict(_TARIFF["fx_rates"])

SAVINGS_PRODUCTS: list[dict[str, Any]] = list(_TARIFF["savings_products"])
TERM_DEPOSIT_PRODUCTS: list[dict[str, Any]] = list(_TARIFF["term_deposit_products"])
CREDIT_PRODUCTS: list[dict[str, Any]] = list(_TARIFF["credit_products"])
SECURITIES_PRODUCTS: list[dict[str, Any]] = list(_TARIFF["securities_products"])


def info() -> dict[str, Any]:
    """Metadados do preçário carregado — útil para introspecção e auditoria."""
    return {
        "version": VERSION,
        "effective_from": EFFECTIVE_FROM,
        "source": SOURCE,
        "source_url": SOURCE_URL,
        "counts": {
            "fees": len(FEES),
            "fx_pairs": len(FX_RATES),
            "savings_products": len(SAVINGS_PRODUCTS),
            "term_deposit_products": len(TERM_DEPOSIT_PRODUCTS),
            "credit_products": len(CREDIT_PRODUCTS),
            "securities_products": len(SECURITIES_PRODUCTS),
        },
    }
