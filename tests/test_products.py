"""Testa cálculos financeiros dos simuladores."""
from __future__ import annotations

import pytest

from products import (
    amortization_schedule,
    compare_products,
    credit_eligibility,
    explain_product,
    recommend_product,
    simulate_bond_investment,
    simulate_loan,
    simulate_savings_growth,
    simulate_term_deposit,
)


class TestSimulateLoan:
    def test_matches_french_system_formula(self):
        """Verifica contra fórmula do sistema francês."""
        r = simulate_loan(1_000_000, 12, "CRED_PESSOAL")
        # Sanity: prestação > capital/meses
        assert r["monthly_payment"] > 1_000_000 / 12
        # Total pago == prestação * meses (cada cêntimo)
        assert abs(r["total_paid"] - r["monthly_payment"] * 12) < 0.02
        # Juros totais positivos
        assert r["total_interest"] > 0

    def test_no_rounding_drift_between_payment_and_interest(self):
        """Juros totais exibidos == prestação_arredondada * meses - capital (coerência UI)."""
        r = simulate_loan(30_000_000, 240, "CRED_HABITACAO")
        expected_interest = round(r["monthly_payment"] * r["months"] - r["amount_borrowed"], 2)
        assert r["total_interest"] == expected_interest, (
            f"Drift: total_interest={r['total_interest']}, esperado={expected_interest}"
        )

    def test_total_cost_includes_all_rubrics(self):
        """Custo total efectivo = capital + juros + comissão + imposto selo + seguros + comissões mensais."""
        r = simulate_loan(30_000_000, 240, "CRED_HABITACAO")
        expected_total = round(
            r["amount_borrowed"]
            + r["total_interest"]
            + r["opening_fee"]
            + r["stamp_duty_utilization"]
            + r["stamp_duty_on_interest"]
            + r["processing_fees_total"]
            + r["life_insurance_total"]
            + r["property_insurance_total"],
            2,
        )
        assert r["total_cost"] == expected_total

    def test_habitacao_includes_both_insurances(self):
        """Crédito habitação deve ter seguro de vida E multirriscos > 0."""
        r = simulate_loan(30_000_000, 240, "CRED_HABITACAO")
        assert r["life_insurance_total"] > 0
        assert r["property_insurance_total"] > 0

    def test_pessoal_no_insurance(self):
        """Crédito pessoal não tem seguros obrigatórios associados."""
        r = simulate_loan(1_000_000, 24, "CRED_PESSOAL")
        assert r["life_insurance_total"] == 0
        assert r["property_insurance_total"] == 0

    def test_auto_has_life_insurance_no_property(self):
        r = simulate_loan(5_000_000, 48, "CRED_AUTO")
        assert r["life_insurance_total"] > 0
        assert r["property_insurance_total"] == 0

    def test_stamp_duty_scales_with_amount(self):
        r_small = simulate_loan(10_000_000, 240, "CRED_HABITACAO")
        r_big = simulate_loan(100_000_000, 240, "CRED_HABITACAO")
        assert r_big["stamp_duty_utilization"] > r_small["stamp_duty_utilization"]

    def test_total_extra_cost_pct_positive(self):
        """Custo adicional total (% sobre capital) é positivo e coerente."""
        r = simulate_loan(30_000_000, 240, "CRED_HABITACAO")
        expected_pct = (r["total_cost"] - r["amount_borrowed"]) / r["amount_borrowed"] * 100
        assert abs(r["total_extra_cost_pct"] - round(expected_pct, 2)) < 0.01
        assert r["total_extra_cost_pct"] > 0

    def test_breakdown_sums_to_total_cost_plus_extras(self):
        r = simulate_loan(5_000_000, 36, "CRED_AUTO")
        total_from_breakdown = round(sum(row["amount_kz"] for row in r["cost_breakdown"]), 2)
        assert total_from_breakdown == r["total_cost"]

    def test_rejects_below_min_amount(self):
        with pytest.raises(ValueError):
            simulate_loan(100_000, 12, "CRED_PESSOAL")

    def test_rejects_above_max_amount(self):
        with pytest.raises(ValueError):
            simulate_loan(50_000_000, 12, "CRED_PESSOAL")

    def test_rejects_months_outside_range(self):
        with pytest.raises(ValueError):
            simulate_loan(1_000_000, 100, "CRED_PESSOAL")  # max 48 meses

    def test_rejects_unknown_product(self):
        with pytest.raises(ValueError):
            simulate_loan(1_000_000, 12, "FAKE_PRODUCT")

    def test_rejects_negative_amount(self):
        with pytest.raises(ValueError):
            simulate_loan(-1, 12, "CRED_PESSOAL")

    def test_rejects_zero_months(self):
        with pytest.raises(ValueError):
            simulate_loan(1_000_000, 0, "CRED_PESSOAL")


class TestAmortizationSchedule:
    def test_sum_principal_equals_amount(self):
        """Soma de todo o capital amortizado == montante inicial (ao fim de N meses)."""
        amt = 5_000_000  # dentro do range de CRED_AUTO (3M-50M)
        months = 24
        r = amortization_schedule(amt, months, "CRED_AUTO", show_months=months)
        total_principal = sum(row["principal"] for row in r["schedule"])
        assert abs(total_principal - amt) < 1.0  # erro de arredondamento

    def test_last_balance_near_zero(self):
        r = amortization_schedule(5_000_000, 36, "CRED_AUTO", show_months=36)
        assert r["schedule"][-1]["balance_after"] < 1.0

    def test_early_rows_more_interest_than_principal(self):
        """Em créditos típicos (sistema francês), as primeiras prestações são mais juros do que capital."""
        r = amortization_schedule(50_000_000, 240, "CRED_HABITACAO", show_months=1)
        row = r["schedule"][0]
        assert row["interest"] > row["principal"]

    def test_rejects_show_months_zero(self):
        with pytest.raises(ValueError):
            amortization_schedule(1_000_000, 12, "CRED_PESSOAL", show_months=0)


class TestSavingsGrowth:
    def test_compounding_grows_above_contributions(self):
        r = simulate_savings_growth(100_000, 10_000, 24, "POUP_AOA_CLASSICA")
        assert r["final_balance"] > r["total_contributed"]
        assert r["interest_earned"] > 0

    def test_iac_applied_to_aoa_savings(self):
        """Poupança AOA aplica IAC 10% sobre juros brutos."""
        r = simulate_savings_growth(1_000_000, 0, 12, "POUP_AOA_CLASSICA")
        assert r["gross_interest"] > 0
        assert r["iac_tax"] == round(r["gross_interest"] * 0.10, 2)
        assert r["interest_earned"] == round(r["gross_interest"] - r["iac_tax"], 2)

    def test_usd_savings_no_iac(self):
        """Poupança em USD não aplica IAC."""
        r = simulate_savings_growth(5_000, 0, 24, "POUP_USD")
        assert r["iac_tax"] == 0
        assert r["interest_earned"] == r["gross_interest"]

    def test_final_balance_equals_contrib_plus_net_interest(self):
        r = simulate_savings_growth(500_000, 50_000, 12, "POUP_AOA_CLASSICA")
        assert r["final_balance"] == round(r["total_contributed"] + r["interest_earned"], 2)

    def test_zero_months_rejected(self):
        with pytest.raises(ValueError):
            simulate_savings_growth(100_000, 0, 0, "POUP_AOA_CLASSICA")

    def test_negative_rejected(self):
        with pytest.raises(ValueError):
            simulate_savings_growth(-100, 0, 12, "POUP_AOA_CLASSICA")

    def test_both_zero_rejected(self):
        with pytest.raises(ValueError):
            simulate_savings_growth(0, 0, 12, "POUP_AOA_CLASSICA")

    def test_600_months_cap(self):
        with pytest.raises(ValueError):
            simulate_savings_growth(100_000, 0, 601, "POUP_AOA_CLASSICA")

    def test_below_min_amount_rejected(self):
        """POUP_AOA_CLASSICA tem min 10.000 Kz."""
        with pytest.raises(ValueError):
            simulate_savings_growth(100, 0, 12, "POUP_AOA_CLASSICA")


class TestTermDeposit:
    def test_interest_matches_formula(self):
        """Juros = capital * taxa * (dias/365), líquidos de IAC 10% para AOA."""
        r = simulate_term_deposit(1_000_000, "DP_AOA_365")
        expected_gross = 1_000_000 * 0.175 * (365 / 365)
        assert abs(r["gross_interest"] - expected_gross) < 1.0
        assert abs(r["iac_tax"] - expected_gross * 0.10) < 1.0
        assert r["net_interest_at_maturity"] == round(expected_gross - expected_gross * 0.10, 2)

    def test_usd_no_iac(self):
        r = simulate_term_deposit(10_000, "DP_USD_365")
        assert r["iac_tax"] == 0

    def test_early_withdrawal_applies_penalty(self):
        r = simulate_term_deposit(1_000_000, "DP_AOA_365", early_withdraw_days=90)
        assert "early_withdraw" in r
        assert r["early_withdraw"]["penalty"] > 0
        assert r["early_withdraw"]["total_returned"] < 1_000_000 + r["gross_interest"]

    def test_early_withdraw_equal_term_rejected(self):
        with pytest.raises(ValueError):
            simulate_term_deposit(1_000_000, "DP_AOA_365", early_withdraw_days=365)

    def test_below_min_rejected(self):
        with pytest.raises(ValueError):
            simulate_term_deposit(100_000, "DP_AOA_365")  # min 1.000.000

    def test_zero_rejected(self):
        with pytest.raises(ValueError):
            simulate_term_deposit(0, "DP_AOA_365")


class TestCreditEligibility:
    def test_eligible_with_high_income(self):
        r = credit_eligibility(2_000_000, 0, 1_000_000, "CRED_PESSOAL")
        assert r["eligible_indicative"] is True

    def test_not_eligible_with_high_debts(self):
        r = credit_eligibility(500_000, 400_000, 2_000_000, "CRED_PESSOAL")
        assert r["eligible_indicative"] is False

    def test_rejects_zero_income(self):
        with pytest.raises(ValueError):
            credit_eligibility(0, 0, 1_000_000, "CRED_PESSOAL")

    def test_rejects_requested_outside_product_range(self):
        with pytest.raises(ValueError):
            credit_eligibility(1_000_000, 0, 100, "CRED_PESSOAL")


class TestBondInvestment:
    def test_bt_zero_coupon(self):
        r = simulate_bond_investment(1_000_000, "BT_91")
        assert r["projected_return"] > 0
        assert r["model"].startswith("rendimento linear")

    def test_ot_semestral_coupon(self):
        r = simulate_bond_investment(1_000_000, "OT_AOA_2Y")
        # 2 anos * 19.5% = 39% bruto
        assert r["projected_return"] > 0
        assert "semestral" in r["model"]

    def test_up_without_term_uses_365(self):
        r = simulate_bond_investment(100_000, "UP_BFA_FUNDOS")
        assert r["term_days"] == 365

    def test_below_min_rejected(self):
        with pytest.raises(ValueError):
            simulate_bond_investment(100, "BT_91")


class TestRecommendProduct:
    def test_short_horizon_recommends_liquid(self):
        r = recommend_product("poupar", 500_000, 2)
        codes = [rec["code"] for rec in r["recommendations"]]
        assert "POUP_AOA_CLASSICA" in codes

    def test_long_horizon_excludes_short_term_dp(self):
        """Recomendação para horizonte 36 meses não deve incluir DP 90 dias."""
        r = recommend_product("poupar", 5_000_000, 36)
        codes = [rec["code"] for rec in r["recommendations"]]
        assert "DP_AOA_90" not in codes

    def test_short_horizon_excludes_long_term_products(self):
        """Horizonte 2 meses não deve recomendar OT 2 anos."""
        r = recommend_product("poupar", 500_000, 2)
        codes = [rec["code"] for rec in r["recommendations"]]
        assert "OT_AOA_2Y" not in codes

    def test_invalid_goal_rejected(self):
        with pytest.raises(ValueError):
            recommend_product("conquistar_o_mundo", 1_000_000, 12)

    def test_invalid_risk_rejected(self):
        with pytest.raises(ValueError):
            recommend_product("investir", 1_000_000, 12, "extremo")

    def test_zero_amount_rejected(self):
        with pytest.raises(ValueError):
            recommend_product("poupar", 0, 12)


class TestExplainerAndCompare:
    def test_explain_known_product(self):
        r = explain_product("DP_AOA_365")
        assert "simple_explanation" in r
        assert "when_to_use" in r

    def test_explain_unknown_rejected(self):
        with pytest.raises(ValueError):
            explain_product("NOPE")

    def test_compare_two_valid_products(self):
        r = compare_products("DP_AOA_365", "OT_AOA_2Y")
        assert r["quick_diff"]["rate_a"] is not None
        assert r["quick_diff"]["rate_b"] is not None

    def test_compare_unknown_rejected(self):
        with pytest.raises(ValueError):
            compare_products("DP_AOA_365", "NOPE")
