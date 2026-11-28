"""Storage local para bfa-mcp (scaffold).

Persiste SIMULAÇÕES de transferências, levantamentos sem cartão, carregamentos
e lote de salários (empresas). TUDO é simulação: nada é enviado ao BFA, nada
é cobrado, nenhuma conta real é tocada.

Ficheiro: `~/.bfa-mcp/state.json`
"""
from __future__ import annotations

import json
import os
import random
import string
import time
import uuid
from pathlib import Path
from typing import Any

_DIR = Path(os.path.expanduser("~")) / ".bfa-mcp"
_FILE = _DIR / "state.json"

_DEFAULT: dict[str, Any] = {
    "simulated_transfers": [],
    "cardless_withdrawals": [],
    "mobile_recharges": [],
    "salary_batches": [],
    "audit_log": [],
}


def _load() -> dict[str, Any]:
    if not _FILE.exists():
        return json.loads(json.dumps(_DEFAULT))
    try:
        with _FILE.open("r", encoding="utf-8") as fh:
            data = json.load(fh)
        for k, v in _DEFAULT.items():
            data.setdefault(k, json.loads(json.dumps(v)))
        return data
    except Exception:
        return json.loads(json.dumps(_DEFAULT))


def _save(data: dict[str, Any]) -> None:
    _DIR.mkdir(parents=True, exist_ok=True)
    with _FILE.open("w", encoding="utf-8") as fh:
        json.dump(data, fh, ensure_ascii=False, indent=2)


def _audit(action: str, payload: dict[str, Any]) -> None:
    state = _load()
    state["audit_log"].append({
        "ts": int(time.time()), "action": action, "payload": payload,
    })
    state["audit_log"] = state["audit_log"][-500:]
    _save(state)


# ----------------------------------------------------------- TRANSFERÊNCIAS

def simulate_transfer(from_iban: str, to_iban: str, amount: float, currency: str,
                      kind: str, description: str = "") -> dict[str, Any]:
    """Regista uma simulação. Nunca executa de facto."""
    if amount <= 0:
        raise ValueError("Montante tem de ser > 0.")
    fee_map = {"internal": 0, "external": 1_500, "kwik": 500, "international": 15_000}
    fee = fee_map.get(kind, 0)
    sim = {
        "id": "sim_" + uuid.uuid4().hex[:8],
        "from_iban": from_iban, "to_iban": to_iban,
        "amount": amount, "currency": currency,
        "kind": kind, "fee_kz": fee,
        "total_debit_kz": amount + fee if currency == "AOA" else amount,
        "description": description,
        "status": "SIMULATED_ONLY",
        "note": "Esta operação NÃO foi executada no BFA. É apenas uma simulação local.",
        "created_at": int(time.time()),
    }
    state = _load()
    state["simulated_transfers"].insert(0, sim)
    _save(state)
    _audit("simulate_transfer", {"id": sim["id"], "kind": kind, "amount": amount})
    return sim


def list_simulations(limit: int = 20) -> list[dict[str, Any]]:
    return _load()["simulated_transfers"][:limit]


def clear_simulations() -> None:
    state = _load()
    state["simulated_transfers"] = []
    _save(state)
    _audit("clear_simulations", {})


# ------------------------------------------------- LEVANTAMENTOS SEM CARTÃO

def generate_cardless_withdrawal(amount: float, from_iban: str) -> dict[str, Any]:
    """Gera código local simulado para levantamento sem cartão. NÃO contacta o BFA."""
    if amount <= 0 or amount > 300_000:
        raise ValueError("Montante entre 1 e 300.000 Kz (regra Multicaixa).")
    code = "".join(random.choices(string.digits, k=8))
    item = {
        "id": "lev_" + uuid.uuid4().hex[:8],
        "amount_kz": amount, "from_iban": from_iban,
        "code": code,
        "expires_in_min": 30,
        "status": "SIMULATED_ONLY",
        "note": "Código NÃO é válido para levantamento real. Apenas demonstração.",
        "created_at": int(time.time()),
    }
    state = _load()
    state["cardless_withdrawals"].insert(0, item)
    _save(state)
    _audit("cardless_withdrawal", {"id": item["id"], "amount": amount})
    return item


# ------------------------------------------------- CARREGAMENTOS TELEFÓNICOS

def simulate_mobile_recharge(number: str, operator: str, amount_kz: float) -> dict[str, Any]:
    if amount_kz < 100 or amount_kz > 50_000:
        raise ValueError("Carregamento entre 100 e 50.000 Kz.")
    item = {
        "id": "rec_" + uuid.uuid4().hex[:8],
        "phone": number, "operator": operator,
        "amount_kz": amount_kz,
        "status": "SIMULATED_ONLY",
        "note": "Carregamento NÃO foi executado. Apenas simulação.",
        "created_at": int(time.time()),
    }
    state = _load()
    state["mobile_recharges"].insert(0, item)
    _save(state)
    _audit("mobile_recharge", {"id": item["id"], "operator": operator, "amount": amount_kz})
    return item


# ---------------------------------------------------- LOTE SALÁRIOS (EMPRESAS)

def prepare_salary_batch(from_iban: str, items: list[dict[str, Any]]) -> dict[str, Any]:
    if not items:
        raise ValueError("Lote de salários vazio.")
    total = sum(float(i["amount"]) for i in items)
    batch = {
        "id": "sal_" + uuid.uuid4().hex[:8],
        "from_iban": from_iban,
        "employees": [{"name": i["name"], "iban": i["iban"], "amount": float(i["amount"])} for i in items],
        "count": len(items),
        "total_kz": total,
        "fee_kz": 1_500 * len(items),
        "status": "SIMULATED_ONLY",
        "note": "Lote NÃO foi submetido ao BFA. Apenas preparação local.",
        "created_at": int(time.time()),
    }
    state = _load()
    state["salary_batches"].insert(0, batch)
    _save(state)
    _audit("salary_batch", {"id": batch["id"], "count": batch["count"], "total": total})
    return batch


def list_salary_batches(limit: int = 10) -> list[dict[str, Any]]:
    return _load()["salary_batches"][:limit]
