"""Storage local SQLite para bfa-mcp (scaffold).

Substitui a persistência JSON por SQLite com:
- WAL mode (melhor concorrência)
- Foreign keys ON
- Permissões restritas no ficheiro (0600 em Unix; Windows ACL herdada)
- Audit log estruturado com retenção
- IBANs mascarados antes de persistir em logs

Nunca toca em sistemas BFA reais. Apenas regista SIMULAÇÕES.
Ficheiro: `~/.bfa-mcp/state.db`
"""
from __future__ import annotations

import json
import os
import secrets
import sqlite3
import stat
import time
import uuid
from contextlib import contextmanager
from pathlib import Path
from typing import Any

from validation import (
    CardlessWithdrawInput,
    MobileRechargeInput,
    SalaryBatchInput,
    TransferInput,
    mask_iban,
)

_DIR = Path(os.path.expanduser("~")) / ".bfa-mcp"
_DB = _DIR / "state.db"

# Retenção para evitar crescimento infinito do audit log
_AUDIT_RETENTION = 500

_SCHEMA = """
CREATE TABLE IF NOT EXISTS simulated_transfers (
    id TEXT PRIMARY KEY,
    from_iban TEXT NOT NULL,
    to_iban TEXT NOT NULL,
    amount REAL NOT NULL CHECK (amount > 0),
    currency TEXT NOT NULL,
    kind TEXT NOT NULL,
    fee_kz REAL NOT NULL DEFAULT 0,
    total_debit_kz REAL NOT NULL,
    description TEXT,
    status TEXT NOT NULL,
    created_at INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS cardless_withdrawals (
    id TEXT PRIMARY KEY,
    amount_kz REAL NOT NULL CHECK (amount_kz > 0 AND amount_kz <= 300000),
    from_iban TEXT NOT NULL,
    code TEXT NOT NULL,
    expires_in_min INTEGER NOT NULL,
    status TEXT NOT NULL,
    created_at INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS mobile_recharges (
    id TEXT PRIMARY KEY,
    phone TEXT NOT NULL,
    operator TEXT NOT NULL,
    amount_kz REAL NOT NULL CHECK (amount_kz >= 100 AND amount_kz <= 50000),
    status TEXT NOT NULL,
    created_at INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS salary_batches (
    id TEXT PRIMARY KEY,
    from_iban TEXT NOT NULL,
    employees_json TEXT NOT NULL,
    employee_count INTEGER NOT NULL,
    total_kz REAL NOT NULL,
    fee_kz REAL NOT NULL,
    status TEXT NOT NULL,
    created_at INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS audit_log (
    ts INTEGER NOT NULL,
    action TEXT NOT NULL,
    payload_json TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_transfers_created ON simulated_transfers(created_at DESC);
CREATE INDEX IF NOT EXISTS idx_batches_created ON salary_batches(created_at DESC);
CREATE INDEX IF NOT EXISTS idx_audit_ts ON audit_log(ts DESC);
"""


def _ensure_dir() -> None:
    _DIR.mkdir(parents=True, exist_ok=True)
    try:
        os.chmod(_DIR, stat.S_IRWXU)  # 700
    except (OSError, NotImplementedError):
        pass  # Windows ignora


def _apply_db_perms() -> None:
    try:
        os.chmod(_DB, stat.S_IRUSR | stat.S_IWUSR)  # 600
    except (OSError, NotImplementedError):
        pass


@contextmanager
def _conn():
    _ensure_dir()
    first = not _DB.exists()
    con = sqlite3.connect(_DB, isolation_level=None, timeout=30.0)
    try:
        con.execute("PRAGMA journal_mode=WAL;")
        con.execute("PRAGMA foreign_keys=ON;")
        con.execute("PRAGMA synchronous=NORMAL;")
        if first:
            con.executescript(_SCHEMA)
            _apply_db_perms()
        con.row_factory = sqlite3.Row
        yield con
    finally:
        con.close()


def _audit(action: str, payload: dict[str, Any]) -> None:
    safe_payload = dict(payload)
    for k in ("from_iban", "to_iban", "iban"):
        if k in safe_payload and isinstance(safe_payload[k], str):
            safe_payload[k] = mask_iban(safe_payload[k])
    with _conn() as con:
        con.execute(
            "INSERT INTO audit_log(ts, action, payload_json) VALUES (?, ?, ?)",
            (int(time.time()), action, json.dumps(safe_payload, ensure_ascii=False)),
        )
        con.execute(
            "DELETE FROM audit_log WHERE rowid NOT IN "
            "(SELECT rowid FROM audit_log ORDER BY ts DESC LIMIT ?)",
            (_AUDIT_RETENTION,),
        )


# ----------------------------------------------------------- TRANSFERÊNCIAS

_FEE_MAP = {"internal": 0, "external": 1_500, "kwik": 500, "international": 15_000}


def simulate_transfer(from_iban: str, to_iban: str, amount: float, currency: str,
                      kind: str, description: str = "") -> dict[str, Any]:
    payload = TransferInput(
        from_iban=from_iban, to_iban=to_iban, amount=amount,
        currency=currency, kind=kind, description=description,
    )
    fee = _FEE_MAP.get(payload.kind, 0)
    total_debit = float(payload.amount) + fee if payload.currency == "AOA" else float(payload.amount)
    sim_id = "sim_" + uuid.uuid4().hex[:8]
    now = int(time.time())
    sim = {
        "id": sim_id,
        "from_iban": payload.from_iban, "to_iban": payload.to_iban,
        "amount": float(payload.amount), "currency": payload.currency,
        "kind": payload.kind, "fee_kz": fee,
        "total_debit_kz": total_debit,
        "description": payload.description,
        "status": "SIMULATED_ONLY",
        "note": "Esta operação NÃO foi executada no BFA. É apenas uma simulação local.",
        "created_at": now,
    }
    with _conn() as con:
        con.execute(
            "INSERT INTO simulated_transfers(id, from_iban, to_iban, amount, currency, kind, "
            "fee_kz, total_debit_kz, description, status, created_at) "
            "VALUES (?,?,?,?,?,?,?,?,?,?,?)",
            (sim_id, payload.from_iban, payload.to_iban, float(payload.amount),
             payload.currency, payload.kind, fee, total_debit,
             payload.description, "SIMULATED_ONLY", now),
        )
    _audit("simulate_transfer", {"id": sim_id, "kind": payload.kind, "amount": float(payload.amount),
                                 "from_iban": payload.from_iban, "to_iban": payload.to_iban})
    return sim


def list_simulations(limit: int = 20) -> list[dict[str, Any]]:
    if limit < 1 or limit > 500:
        raise ValueError("limit entre 1 e 500.")
    with _conn() as con:
        rows = con.execute(
            "SELECT * FROM simulated_transfers ORDER BY created_at DESC LIMIT ?", (limit,)
        ).fetchall()
    return [dict(r) for r in rows]


def clear_simulations() -> None:
    with _conn() as con:
        con.execute("DELETE FROM simulated_transfers")
    _audit("clear_simulations", {})


# --------------------------------------------- LEVANTAMENTOS SEM CARTÃO

def generate_cardless_withdrawal(amount: float, from_iban: str) -> dict[str, Any]:
    payload = CardlessWithdrawInput(amount_kz=amount, from_iban=from_iban)
    # Código criptograficamente seguro (secrets, não random)
    code = "".join(secrets.choice("0123456789") for _ in range(8))
    item_id = "lev_" + uuid.uuid4().hex[:8]
    now = int(time.time())
    item = {
        "id": item_id, "amount_kz": float(payload.amount_kz),
        "from_iban": payload.from_iban, "code": code,
        "expires_in_min": 30, "status": "SIMULATED_ONLY",
        "note": "Código NÃO é válido para levantamento real. Apenas demonstração.",
        "created_at": now,
    }
    with _conn() as con:
        con.execute(
            "INSERT INTO cardless_withdrawals(id, amount_kz, from_iban, code, expires_in_min, status, created_at) "
            "VALUES (?,?,?,?,?,?,?)",
            (item_id, float(payload.amount_kz), payload.from_iban, code, 30, "SIMULATED_ONLY", now),
        )
    _audit("cardless_withdrawal", {"id": item_id, "amount": float(payload.amount_kz),
                                   "from_iban": payload.from_iban})
    return item


# --------------------------------------------- CARREGAMENTOS

def simulate_mobile_recharge(number: str, operator: str, amount_kz: float) -> dict[str, Any]:
    payload = MobileRechargeInput(phone=number, operator=operator, amount_kz=amount_kz)
    item_id = "rec_" + uuid.uuid4().hex[:8]
    now = int(time.time())
    item = {
        "id": item_id, "phone": payload.phone, "operator": payload.operator,
        "amount_kz": float(payload.amount_kz), "status": "SIMULATED_ONLY",
        "note": "Carregamento NÃO foi executado. Apenas simulação.",
        "created_at": now,
    }
    with _conn() as con:
        con.execute(
            "INSERT INTO mobile_recharges(id, phone, operator, amount_kz, status, created_at) "
            "VALUES (?,?,?,?,?,?)",
            (item_id, payload.phone, payload.operator, float(payload.amount_kz), "SIMULATED_ONLY", now),
        )
    _audit("mobile_recharge", {"id": item_id, "operator": payload.operator,
                               "amount": float(payload.amount_kz)})
    return item


# --------------------------------------------- LOTE SALÁRIOS

def prepare_salary_batch(from_iban: str, items: list[dict[str, Any]]) -> dict[str, Any]:
    payload = SalaryBatchInput(from_iban=from_iban, employees=items)
    total = sum(float(e.amount) for e in payload.employees)
    fee = 1_500 * len(payload.employees)
    batch_id = "sal_" + uuid.uuid4().hex[:8]
    now = int(time.time())
    employees_serialized = [
        {"name": e.name, "iban": e.iban, "amount": float(e.amount)}
        for e in payload.employees
    ]
    batch = {
        "id": batch_id, "from_iban": payload.from_iban,
        "employees": employees_serialized,
        "count": len(employees_serialized), "total_kz": total,
        "fee_kz": fee, "status": "SIMULATED_ONLY",
        "note": "Lote NÃO foi submetido ao BFA. Apenas preparação local.",
        "created_at": now,
    }
    with _conn() as con:
        con.execute(
            "INSERT INTO salary_batches(id, from_iban, employees_json, employee_count, "
            "total_kz, fee_kz, status, created_at) VALUES (?,?,?,?,?,?,?,?)",
            (batch_id, payload.from_iban, json.dumps(employees_serialized, ensure_ascii=False),
             len(employees_serialized), total, fee, "SIMULATED_ONLY", now),
        )
    _audit("salary_batch", {"id": batch_id, "count": len(employees_serialized), "total": total,
                            "from_iban": payload.from_iban})
    return batch


def list_salary_batches(limit: int = 10) -> list[dict[str, Any]]:
    if limit < 1 or limit > 100:
        raise ValueError("limit entre 1 e 100.")
    with _conn() as con:
        rows = con.execute(
            "SELECT id, from_iban, employees_json, employee_count, total_kz, fee_kz, status, created_at "
            "FROM salary_batches ORDER BY created_at DESC LIMIT ?",
            (limit,),
        ).fetchall()
    out = []
    for r in rows:
        d = dict(r)
        d["employees"] = json.loads(d.pop("employees_json"))
        out.append(d)
    return out
