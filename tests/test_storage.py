"""Testa persistência SQLite + validação integrada."""
from __future__ import annotations

import pytest
from pydantic import ValidationError

import storage

VALID_IBAN = "AO06.9999.0000.0000.0000.0001.0"
VALID_IBAN_2 = "AO06.9999.0000.0000.0000.0002.0"


def test_simulate_transfer_roundtrip():
    sim = storage.simulate_transfer(VALID_IBAN, VALID_IBAN_2, 100_000, "AOA", "internal", "teste")
    assert sim["status"] == "SIMULATED_ONLY"
    assert sim["fee_kz"] == 0

    sims = storage.list_simulations(10)
    assert any(s["id"] == sim["id"] for s in sims)


def test_simulate_transfer_rejects_invalid_iban():
    with pytest.raises(ValidationError):
        storage.simulate_transfer("nope", VALID_IBAN_2, 100, "AOA", "internal")


def test_simulate_transfer_rejects_zero():
    with pytest.raises(ValidationError):
        storage.simulate_transfer(VALID_IBAN, VALID_IBAN_2, 0, "AOA", "internal")


def test_simulate_transfer_rejects_bad_kind():
    with pytest.raises(ValidationError):
        storage.simulate_transfer(VALID_IBAN, VALID_IBAN_2, 100, "AOA", "bogus")


def test_cardless_withdrawal_caps_at_multicaixa_limit():
    with pytest.raises(ValidationError):
        storage.generate_cardless_withdrawal(500_000, VALID_IBAN)


def test_cardless_code_is_8_digits():
    item = storage.generate_cardless_withdrawal(20_000, VALID_IBAN)
    assert len(item["code"]) == 8
    assert item["code"].isdigit()


def test_mobile_recharge_validates_operator():
    with pytest.raises(ValidationError):
        storage.simulate_mobile_recharge("923123456", "Vodafone", 1_000)


def test_mobile_recharge_caps_amount():
    with pytest.raises(ValidationError):
        storage.simulate_mobile_recharge("923123456", "Unitel", 100_000)


def test_salary_batch_validates_each_employee():
    with pytest.raises(ValidationError):
        storage.prepare_salary_batch(VALID_IBAN, [
            {"name": "A", "iban": VALID_IBAN, "amount": 500_000},
            {"name": "B", "iban": "nope", "amount": 400_000},  # inválido
        ])


def test_salary_batch_computes_totals():
    batch = storage.prepare_salary_batch(VALID_IBAN, [
        {"name": "A", "iban": VALID_IBAN, "amount": 500_000},
        {"name": "B", "iban": VALID_IBAN_2, "amount": 400_000},
    ])
    assert batch["count"] == 2
    assert batch["total_kz"] == 900_000
    assert batch["fee_kz"] == 3_000  # 1500 * 2


def test_list_simulations_limit_bounds():
    with pytest.raises(ValueError):
        storage.list_simulations(0)
    with pytest.raises(ValueError):
        storage.list_simulations(1000)


def test_audit_log_masks_ibans():
    storage.simulate_transfer(VALID_IBAN, VALID_IBAN_2, 100_000, "AOA", "internal")
    with storage._conn() as con:
        rows = con.execute("SELECT payload_json FROM audit_log").fetchall()
    assert rows
    for r in rows:
        assert VALID_IBAN not in r["payload_json"]
        assert VALID_IBAN_2 not in r["payload_json"]
