"""Testa schemas Pydantic e utilities de validação."""
from __future__ import annotations

import pytest
from pydantic import ValidationError

from validation import (
    CardlessWithdrawInput,
    SalaryBatchInput,
    SavingsGrowthInput,
    TransferInput,
    is_valid_iban_ao,
    mask_iban,
    mask_phone,
)

VALID_IBAN = "AO06.9999.0000.0000.0000.0001.0"  # demo IBAN (banco 9999 inexistente)


class TestIBAN:
    def test_valid_ao_iban(self):
        assert is_valid_iban_ao(VALID_IBAN)
        assert is_valid_iban_ao("AO0600060000123456789012 3".replace(" ", ""))

    @pytest.mark.parametrize("bad", [
        "", "XX06.0006.0000.1234.5678.9012.3",
        "AO06.0006.0000.1234.5678.9012",  # curto
        "PT50.0006.0000.1234.5678.9012.3",  # IBAN PT
        None, 123,
    ])
    def test_invalid_ibans_rejected(self, bad):
        assert not is_valid_iban_ao(bad)

    def test_mask_iban_hides_middle(self):
        m = mask_iban(VALID_IBAN)
        assert "***" in m
        assert m.startswith("AO06")
        assert len(m) < len(VALID_IBAN.replace(".", ""))

    def test_mask_phone(self):
        assert "***" in mask_phone("+244923123456")


class TestTransferInput:
    def test_valid_internal(self):
        t = TransferInput(from_iban=VALID_IBAN, to_iban="AO06.0006.0000.9999.9999.9999.9",
                          amount=1000, currency="AOA", kind="internal")
        assert t.kind == "internal"

    def test_zero_amount_rejected(self):
        with pytest.raises(ValidationError):
            TransferInput(from_iban=VALID_IBAN, to_iban="x", amount=0,
                          currency="AOA", kind="internal")

    def test_negative_amount_rejected(self):
        with pytest.raises(ValidationError):
            TransferInput(from_iban=VALID_IBAN, to_iban="x", amount=-1,
                          currency="AOA", kind="internal")

    def test_invalid_currency_rejected(self):
        with pytest.raises(ValidationError):
            TransferInput(from_iban=VALID_IBAN, to_iban="x", amount=10,
                          currency="BTC", kind="internal")

    def test_invalid_kind_rejected(self):
        with pytest.raises(ValidationError):
            TransferInput(from_iban=VALID_IBAN, to_iban="x", amount=10,
                          currency="AOA", kind="bogus")

    def test_invalid_from_iban_rejected(self):
        with pytest.raises(ValidationError):
            TransferInput(from_iban="nope", to_iban="x", amount=10,
                          currency="AOA", kind="internal")

    def test_description_too_long(self):
        with pytest.raises(ValidationError):
            TransferInput(from_iban=VALID_IBAN, to_iban="x", amount=10,
                          currency="AOA", kind="internal", description="a" * 200)


class TestCardlessWithdraw:
    def test_ok(self):
        c = CardlessWithdrawInput(amount_kz=20_000, from_iban=VALID_IBAN)
        assert c.amount_kz == 20_000

    def test_exceeds_multicaixa_cap(self):
        with pytest.raises(ValidationError):
            CardlessWithdrawInput(amount_kz=500_000, from_iban=VALID_IBAN)

    def test_zero_rejected(self):
        with pytest.raises(ValidationError):
            CardlessWithdrawInput(amount_kz=0, from_iban=VALID_IBAN)


class TestSalaryBatch:
    def test_valid(self):
        b = SalaryBatchInput(from_iban=VALID_IBAN, employees=[
            {"name": "A", "iban": VALID_IBAN, "amount": 500_000},
        ])
        assert len(b.employees) == 1

    def test_empty_rejected(self):
        with pytest.raises(ValidationError):
            SalaryBatchInput(from_iban=VALID_IBAN, employees=[])

    def test_too_many_rejected(self):
        with pytest.raises(ValidationError):
            SalaryBatchInput(from_iban=VALID_IBAN, employees=[
                {"name": f"E{i}", "iban": VALID_IBAN, "amount": 1} for i in range(600)
            ])

    def test_invalid_employee_iban_rejected(self):
        with pytest.raises(ValidationError):
            SalaryBatchInput(from_iban=VALID_IBAN, employees=[
                {"name": "X", "iban": "nope", "amount": 1},
            ])

    def test_negative_amount_rejected(self):
        with pytest.raises(ValidationError):
            SalaryBatchInput(from_iban=VALID_IBAN, employees=[
                {"name": "X", "iban": VALID_IBAN, "amount": -100},
            ])


class TestSavingsGrowthInput:
    def test_zero_months_rejected(self):
        with pytest.raises(ValidationError):
            SavingsGrowthInput(initial=1000, monthly_contribution=0, months=0,
                               product_code="POUP_AOA_CLASSICA")

    def test_too_many_months_rejected(self):
        with pytest.raises(ValidationError):
            SavingsGrowthInput(initial=1000, monthly_contribution=0, months=10_000,
                               product_code="POUP_AOA_CLASSICA")
