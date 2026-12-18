"""Testa o simulador cambial (buy/sell + imposto de selo)."""
from __future__ import annotations

import asyncio

import pytest

from bfa_client import fx_simulate


def _run(coro):
    return asyncio.get_event_loop().run_until_complete(coro) if False else asyncio.run(coro)


class TestFxSimulate:
    def test_usd_to_aoa_uses_buy_rate(self):
        """Cliente vende USD ao banco → cotação de COMPRA (buy=918.50)."""
        r = _run(fx_simulate("USD", "AOA", 100))
        # 100 USD × 918.50 = 91 850 Kz
        assert abs(r["amount_to"] - 91_850.00) < 0.01
        assert r["pair"] == "USD_AOA"

    def test_aoa_to_usd_uses_sell_rate(self):
        """Cliente compra USD ao banco → cotação de VENDA (sell=942.75)."""
        r = _run(fx_simulate("AOA", "USD", 942_750))
        # 942 750 Kz / 942.75 = 1 000 USD
        assert abs(r["amount_to"] - 1_000.00) < 0.01

    def test_usd_to_aoa_better_than_aoa_to_usd_roundtrip(self):
        """Round-trip tem perda por causa do spread buy/sell."""
        r1 = _run(fx_simulate("USD", "AOA", 100))
        r2 = _run(fx_simulate("AOA", "USD", r1["amount_to"]))
        assert r2["amount_to"] < 100  # perda pelo spread

    def test_stamp_duty_on_aoa_side(self):
        """Imposto de selo 0,1% é calculado sobre o lado em AOA da operação."""
        r = _run(fx_simulate("USD", "AOA", 100))
        # Lado AOA: 91 850 × 0,1% = 91,85
        assert abs(r["stamp_duty_kz"] - 91.85) < 0.01

    def test_same_currency_rejected(self):
        with pytest.raises(ValueError):
            _run(fx_simulate("AOA", "AOA", 1000))

    def test_zero_amount_rejected(self):
        with pytest.raises(ValueError):
            _run(fx_simulate("USD", "AOA", 0))

    def test_eur_to_aoa(self):
        r = _run(fx_simulate("EUR", "AOA", 100))
        # 100 EUR × 985.20 (buy) = 98 520 Kz
        assert abs(r["amount_to"] - 98_520.00) < 0.01

    def test_unknown_pair_rejected(self):
        with pytest.raises(ValueError):
            _run(fx_simulate("JPY", "AOA", 1000))
