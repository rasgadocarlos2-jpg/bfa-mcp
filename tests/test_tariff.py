"""Tests for the externalized tariff loader (`tariff.py`).

These guarantee that config/tariff_v71.json stays complete and self-consistent:
if someone edits the JSON for a new BNA rate change or a BFA preçário v72,
the test suite surfaces missing keys, empty lists, or dangling product codes
before anything ships.
"""
from __future__ import annotations

import pytest

import tariff


def test_version_metadata_present():
    info = tariff.info()
    assert info["version"], "tariff version must be set"
    assert info["effective_from"], "tariff effective_from must be set"
    # effective_from must look like an ISO date (YYYY-MM-DD)
    assert len(info["effective_from"]) == 10
    assert info["effective_from"][4] == "-" and info["effective_from"][7] == "-"


def test_all_product_tables_non_empty():
    assert tariff.SAVINGS_PRODUCTS, "savings_products must not be empty"
    assert tariff.TERM_DEPOSIT_PRODUCTS, "term_deposit_products must not be empty"
    assert tariff.CREDIT_PRODUCTS, "credit_products must not be empty"
    assert tariff.SECURITIES_PRODUCTS, "securities_products must not be empty"


def test_fees_and_fx_non_empty():
    assert tariff.FEES, "fees must not be empty"
    assert tariff.FX_RATES, "fx_rates must not be empty"


def test_macro_values_sane():
    assert 0 < tariff.TAXA_BNA_PCT < 100
    assert 0 < tariff.INFLACAO_ANUAL_PCT < 100
    assert 0 <= tariff.IAC_PCT_AOA <= 100
    assert 0 <= tariff.IAC_PCT_USD <= 100
    assert 0 < tariff.MAX_EFFORT_PCT < 100


@pytest.mark.parametrize("table_name,required_keys", [
    ("SAVINGS_PRODUCTS", {"code", "name", "currency", "annual_rate_pct", "min_amount"}),
    ("TERM_DEPOSIT_PRODUCTS", {"code", "name", "currency", "term_days",
                                "annual_rate_pct", "min_amount",
                                "early_withdraw_penalty_pct"}),
    ("CREDIT_PRODUCTS", {"code", "name", "min_amount", "max_amount",
                          "min_term_months", "max_term_months",
                          "annual_rate_pct", "taeg_pct", "opening_fee_pct",
                          "requirements"}),
    ("SECURITIES_PRODUCTS", {"code", "name", "issuer", "currency",
                              "indicative_yield_pct", "min_amount", "risk"}),
])
def test_product_rows_have_required_keys(table_name, required_keys):
    table = getattr(tariff, table_name)
    for row in table:
        missing = required_keys - set(row)
        assert not missing, (
            f"{table_name} row {row.get('code')!r} is missing {sorted(missing)}"
        )


def test_product_codes_unique_within_each_table():
    for name in ("SAVINGS_PRODUCTS", "TERM_DEPOSIT_PRODUCTS",
                 "CREDIT_PRODUCTS", "SECURITIES_PRODUCTS"):
        table = getattr(tariff, name)
        codes = [p["code"] for p in table]
        assert len(codes) == len(set(codes)), f"duplicate code in {name}"


def test_products_module_re_exports_match_tariff():
    """products.py must expose the same tables as tariff.py (one source of truth)."""
    import products
    assert products.SAVINGS_PRODUCTS is tariff.SAVINGS_PRODUCTS
    assert products.TERM_DEPOSIT_PRODUCTS is tariff.TERM_DEPOSIT_PRODUCTS
    assert products.CREDIT_PRODUCTS is tariff.CREDIT_PRODUCTS
    assert products.SECURITIES_PRODUCTS is tariff.SECURITIES_PRODUCTS
