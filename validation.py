"""Validação centralizada (Pydantic) para bfa-mcp.

Todas as entradas de ferramentas MCP e funções do storage passam por
schemas definidos aqui. Fail fast, never silent.
"""
from __future__ import annotations

import re
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, Field, field_validator

# IBAN angolano: AO06 + 21 dígitos, com pontos/espaços opcionais
_IBAN_RE = re.compile(r"^AO06\.?\d{4}\.?\d{4}\.?\d{4}\.?\d{4}\.?\d{4}\.?\d{1}$")

ACCOUNT_SCOPES = ("particulares", "empresas")
CURRENCIES = ("AOA", "USD", "EUR", "ZAR", "GBP")
TRANSFER_KINDS = ("internal", "external", "kwik", "international")
FAVORITES_KINDS = ("restaurants", "dishes", "pharmacies")
RISK_LEVELS = ("baixo", "medio", "alto")
GOALS = ("poupar", "investir", "financiar")

MAX_AMOUNT_AOA = Decimal("10_000_000_000")   # 10 mil milhões Kz (cap defensivo)
MAX_AMOUNT_USD = Decimal("50_000_000")
MAX_BATCH_EMPLOYEES = 500
MAX_LOAN_MONTHS = 360                         # 30 anos
MAX_SAVINGS_MONTHS = 600                      # 50 anos
MAX_STATEMENT_DAYS = 365
MAX_STATEMENT_LIMIT = 200


def is_valid_iban_ao(value: str) -> bool:
    """IBAN AO superficial. Não valida checksum (fora de scope do scaffold)."""
    if not isinstance(value, str):
        return False
    return bool(_IBAN_RE.match(value.strip()))


def mask_iban(iban: str) -> str:
    """Devolve IBAN mascarado para logs/outputs: AO06.XXXX.****.****.****.****.3"""
    clean = iban.replace(".", "").replace(" ", "")
    if len(clean) < 10:
        return "****"
    return f"{clean[:6]}***{clean[-3:]}"


def mask_phone(phone: str) -> str:
    clean = re.sub(r"\D", "", phone)
    if len(clean) < 6:
        return "***"
    return f"{clean[:3]}***{clean[-3:]}"


class AmountKz(BaseModel):
    value: Decimal

    @field_validator("value")
    @classmethod
    def positive_and_capped(cls, v: Decimal) -> Decimal:
        if v <= 0:
            raise ValueError("Montante tem de ser > 0.")
        if v > MAX_AMOUNT_AOA:
            raise ValueError(f"Montante excede o limite de {MAX_AMOUNT_AOA:,} Kz.")
        return v


class TransferInput(BaseModel):
    from_iban: str
    to_iban: str = Field(min_length=3)
    amount: Decimal
    currency: Literal["AOA", "USD", "EUR"]
    kind: Literal["internal", "external", "kwik", "international"]
    description: str = Field(default="", max_length=140)

    @field_validator("amount")
    @classmethod
    def positive(cls, v: Decimal) -> Decimal:
        if v <= 0:
            raise ValueError("Montante tem de ser > 0.")
        cap = MAX_AMOUNT_USD if v > MAX_AMOUNT_AOA else MAX_AMOUNT_AOA
        if v > cap:
            raise ValueError("Montante excede o limite defensivo.")
        return v

    @field_validator("from_iban")
    @classmethod
    def validate_from_iban(cls, v: str) -> str:
        if not is_valid_iban_ao(v):
            raise ValueError("from_iban não é um IBAN angolano válido (formato esperado AO06...).")
        return v


class CardlessWithdrawInput(BaseModel):
    amount_kz: Decimal = Field(gt=0, le=Decimal("300_000"))  # regra Multicaixa
    from_iban: str

    @field_validator("from_iban")
    @classmethod
    def validate_iban(cls, v: str) -> str:
        if not is_valid_iban_ao(v):
            raise ValueError("from_iban não é IBAN angolano válido.")
        return v


class MobileRechargeInput(BaseModel):
    phone: str
    operator: Literal["Unitel", "Africell", "Movicel"]
    amount_kz: Decimal = Field(gt=99, le=50_000)

    @field_validator("phone")
    @classmethod
    def ao_phone(cls, v: str) -> str:
        clean = re.sub(r"\D", "", v)
        if len(clean) < 9 or len(clean) > 12:
            raise ValueError("Número de telefone angolano inválido (esperado 9 dígitos, opcionalmente com +244).")
        return v


class SalaryEmployee(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    iban: str
    amount: Decimal = Field(gt=0, le=MAX_AMOUNT_AOA)

    @field_validator("iban")
    @classmethod
    def valid_iban(cls, v: str) -> str:
        if not is_valid_iban_ao(v):
            raise ValueError("IBAN do funcionário inválido.")
        return v


class SalaryBatchInput(BaseModel):
    from_iban: str
    employees: list[SalaryEmployee] = Field(min_length=1, max_length=MAX_BATCH_EMPLOYEES)

    @field_validator("from_iban")
    @classmethod
    def valid_iban(cls, v: str) -> str:
        if not is_valid_iban_ao(v):
            raise ValueError("from_iban inválido.")
        return v


class LoanSimulationInput(BaseModel):
    amount: Decimal
    months: int = Field(ge=1, le=MAX_LOAN_MONTHS)
    product_code: str


class SavingsGrowthInput(BaseModel):
    initial: Decimal = Field(ge=0)
    monthly_contribution: Decimal = Field(ge=0)
    months: int = Field(ge=1, le=MAX_SAVINGS_MONTHS)
    product_code: str


class TermDepositInput(BaseModel):
    amount: Decimal = Field(gt=0, le=MAX_AMOUNT_AOA)
    product_code: str
    early_withdraw_days: int | None = Field(default=None, ge=1, le=10_000)


class BondInvestmentInput(BaseModel):
    amount: Decimal = Field(gt=0, le=MAX_AMOUNT_AOA)
    product_code: str


class EligibilityInput(BaseModel):
    monthly_income: Decimal = Field(gt=0, le=MAX_AMOUNT_AOA)
    existing_monthly_debts: Decimal = Field(ge=0, le=MAX_AMOUNT_AOA)
    requested_amount: Decimal = Field(gt=0, le=MAX_AMOUNT_AOA)
    product_code: str


class RecommendInput(BaseModel):
    goal: Literal["poupar", "investir", "financiar"]
    amount: Decimal = Field(gt=0)
    horizon_months: int = Field(ge=1, le=MAX_SAVINGS_MONTHS)
    risk_tolerance: Literal["baixo", "medio", "alto"] = "medio"


class StatementInput(BaseModel):
    iban: str
    days: int = Field(ge=1, le=MAX_STATEMENT_DAYS)
    limit: int = Field(ge=1, le=MAX_STATEMENT_LIMIT)

    @field_validator("iban")
    @classmethod
    def valid_iban(cls, v: str) -> str:
        if not is_valid_iban_ao(v):
            raise ValueError("IBAN inválido.")
        return v


class AccountsScopeInput(BaseModel):
    scope: Literal["particulares", "empresas"] = "particulares"
