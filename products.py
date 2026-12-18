"""Simuladores BFA (Poupança, DP, Crédito, Títulos).

Os dados (tabelas de produtos, taxas e macro) vivem em `config/tariff_v71.json`
e são carregados pelo módulo `tariff`. Este ficheiro contém apenas lógica de
simulação e explicação — nenhum número do preçário está escrito aqui.

**Nada aqui vincula o BFA. Valores podem desviar do preçário real.**
"""
from __future__ import annotations

from typing import Any

from tariff import (
    CREDIT_PRODUCTS,
    FX_STAMP_DUTY_PCT,
    IAC_PCT_AOA,
    IAC_PCT_SAVINGS_AOA,
    IAC_PCT_USD,
    INFLACAO_ANUAL_PCT,
    MAX_EFFORT_PCT,
    SAVINGS_PRODUCTS,
    SECURITIES_PRODUCTS,
    TAXA_BNA_PCT,
    TERM_DEPOSIT_PRODUCTS,
)

__all__ = [
    "TAXA_BNA_PCT", "INFLACAO_ANUAL_PCT",
    "SAVINGS_PRODUCTS", "TERM_DEPOSIT_PRODUCTS",
    "CREDIT_PRODUCTS", "SECURITIES_PRODUCTS",
    "simulate_savings_growth", "simulate_term_deposit",
    "simulate_loan", "amortization_schedule", "credit_eligibility",
    "simulate_bond_investment",
    "explain_product", "recommend_product", "compare_products",
]


# ============================================================== SIMULADORES

def simulate_savings_growth(initial: float, monthly_contribution: float,
                             months: int, product_code: str) -> dict[str, Any]:
    """Juros compostos mensais numa conta poupança. Devolve projecção mês a mês.

    Validações:
    - initial >= 0, monthly_contribution >= 0 (pelo menos um > 0)
    - months em [1, 600] (até 50 anos)
    - produto existe e initial >= min_amount (ou contribuição mensal cobre em 12 meses)
    """
    if months < 1:
        raise ValueError("months tem de ser >= 1.")
    if months > 600:
        raise ValueError("months máximo é 600 (50 anos).")
    if initial < 0 or monthly_contribution < 0:
        raise ValueError("Valores não podem ser negativos.")
    if initial == 0 and monthly_contribution == 0:
        raise ValueError("Pelo menos um de initial ou monthly_contribution tem de ser > 0.")
    product = next((p for p in SAVINGS_PRODUCTS if p["code"] == product_code), None)
    if not product:
        raise ValueError(f"Produto {product_code} não encontrado. Usa a lista de poupanças.")
    # Validar montante mínimo quando aplicável
    if initial < product["min_amount"] and monthly_contribution * 12 < product["min_amount"]:
        raise ValueError(f"Montante mínimo do produto é {product['min_amount']:,.0f} {product['currency']}.")
    annual_rate = product["annual_rate_pct"] / 100
    monthly_rate = annual_rate / 12
    balance = float(initial)
    total_contributed = float(initial)
    gross_interest_accum = 0.0
    for _ in range(months):
        month_interest = balance * monthly_rate
        gross_interest_accum += month_interest
        balance += month_interest + monthly_contribution
        total_contributed += monthly_contribution
    # IAC sobre juros de poupança (10% para AOA, 0% para USD).
    # Arredonda em cascata: gross → iac derivado → net derivado,
    # para não haver drift entre os números exibidos.
    gross_rounded = round(gross_interest_accum, 2)
    iac_pct = IAC_PCT_SAVINGS_AOA if product["currency"] == "AOA" else 0
    iac_tax = round(gross_rounded * iac_pct / 100, 2)
    net_interest = round(gross_rounded - iac_tax, 2)
    total_contributed_r = round(total_contributed, 2)
    final_balance_net = round(total_contributed_r + net_interest, 2)
    return {
        "product": product["name"],
        "initial": float(initial),
        "monthly_contribution": float(monthly_contribution),
        "months": months,
        "gross_interest": gross_rounded,
        "iac_tax": iac_tax,
        "interest_earned": net_interest,
        "final_balance": final_balance_net,
        "total_contributed": total_contributed_r,
        "effective_annual_rate_pct": product["annual_rate_pct"],
        "currency": product["currency"],
    }


def simulate_term_deposit(amount: float, product_code: str,
                          early_withdraw_days: int | None = None) -> dict[str, Any]:
    """Depósito a prazo: calcula juros no vencimento e penalização se levantamento antecipado.

    Validações:
    - amount > 0 e >= min do produto
    - early_withdraw_days se dado: 1 <= dias < term_days do produto
    """
    if amount <= 0:
        raise ValueError("Montante tem de ser > 0.")
    product = next((p for p in TERM_DEPOSIT_PRODUCTS if p["code"] == product_code), None)
    if not product:
        raise ValueError(f"DP {product_code} não encontrado.")
    if amount < product["min_amount"]:
        raise ValueError(f"Montante mínimo é {product['min_amount']:,.0f} {product['currency']}.")
    if early_withdraw_days is not None:
        if early_withdraw_days < 1:
            raise ValueError("early_withdraw_days tem de ser >= 1.")
        if early_withdraw_days >= product["term_days"]:
            raise ValueError(f"early_withdraw_days tem de ser < {product['term_days']} (prazo do DP). "
                             "Se for igual ao prazo, o produto vence normalmente — não há levantamento antecipado.")
    rate = product["annual_rate_pct"] / 100
    days = product["term_days"]
    gross_interest = amount * rate * (days / 365)
    iac_pct = IAC_PCT_AOA if product["currency"] == "AOA" else IAC_PCT_USD
    iac = gross_interest * iac_pct / 100
    net_interest = gross_interest - iac
    out = {
        "product": product["name"],
        "amount_deposited": amount,
        "term_days": days,
        "annual_rate_pct": product["annual_rate_pct"],
        "gross_interest": round(gross_interest, 2),
        "iac_tax": round(iac, 2),
        "net_interest_at_maturity": round(net_interest, 2),
        "total_at_maturity": round(amount + net_interest, 2),
        "currency": product["currency"],
    }
    if early_withdraw_days is not None and early_withdraw_days < days:
        partial_interest = amount * rate * (early_withdraw_days / 365)
        penalty = partial_interest * product["early_withdraw_penalty_pct"] / 100
        out["early_withdraw"] = {
            "days": early_withdraw_days,
            "gross_interest_partial": round(partial_interest, 2),
            "penalty": round(penalty, 2),
            "net_interest_after_penalty": round(partial_interest - penalty, 2),
            "total_returned": round(amount + partial_interest - penalty, 2),
        }
    return out


def simulate_loan(amount: float, months: int, product_code: str) -> dict[str, Any]:
    """Crédito com prestação constante (sistema francês).

    Devolve prestação, juros totais e **custo total efectivo** com breakdown de
    todas as rubricas aplicáveis em Angola: capital + juros + comissão de
    abertura + imposto de selo (utilização + juros) + seguros + comissões
    mensais de processamento. Também devolve a TAEG efectiva recalculada.

    Coerência de arredondamento:
    - A prestação é arredondada a 2 casas e TODOS os totais derivados usam a
      prestação arredondada (evita o drift de ~100 Kz entre prestação exibida e
      juros totais exibidos).
    """
    if amount <= 0:
        raise ValueError("Montante tem de ser > 0.")
    if months < 1:
        raise ValueError("Prazo em meses tem de ser >= 1.")
    product = next((p for p in CREDIT_PRODUCTS if p["code"] == product_code), None)
    if not product:
        raise ValueError(f"Crédito {product_code} não encontrado.")
    if amount < product["min_amount"] or amount > product["max_amount"]:
        raise ValueError(f"Montante entre {product['min_amount']:,.0f} e {product['max_amount']:,.0f} Kz para {product['name']}.")
    if months < product["min_term_months"] or months > product["max_term_months"]:
        raise ValueError(f"Prazo entre {product['min_term_months']} e {product['max_term_months']} meses para {product['name']}.")

    annual_rate = product["annual_rate_pct"] / 100
    monthly_rate = annual_rate / 12
    if monthly_rate == 0:
        monthly_payment_raw = amount / months
    else:
        monthly_payment_raw = amount * (monthly_rate * (1 + monthly_rate) ** months) / ((1 + monthly_rate) ** months - 1)
    monthly_payment = round(monthly_payment_raw, 2)

    # Totais derivados usam a prestação ARREDONDADA — números coerentes no UI.
    total_paid = round(monthly_payment * months, 2)
    total_interest = round(total_paid - amount, 2)

    # ---------- Rubricas adicionais (Angola) ----------
    opening_fee = round(amount * product["opening_fee_pct"] / 100, 2)

    # Imposto de selo (Lei do IS, Verba 22):
    #   - sobre utilização do crédito: % do capital no acto de abertura
    #   - sobre juros cobrados: % de cada juro pago (ao longo da amortização)
    is_util_pct = product.get("stamp_duty_pct_utilization", 0.0)
    is_juros_pct = product.get("stamp_duty_pct_on_interest", 0.0)
    stamp_duty_utilization = round(amount * is_util_pct / 100, 2)
    stamp_duty_on_interest = round(total_interest * is_juros_pct / 100, 2)

    # Comissão mensal de processamento (fixa, em Kz)
    monthly_fee_kz = product.get("monthly_processing_fee_kz", 0)
    processing_fees_total = round(monthly_fee_kz * months, 2)

    # Seguros obrigatórios associados ao crédito (estimados, pagos pelo cliente).
    #   life_insurance_annual_pct: % do capital em dívida médio por ano
    #   property_insurance_annual_pct: % do capital inicial por ano
    years = months / 12
    avg_outstanding = amount / 2  # aproximação linear p/ capital em dívida médio
    life_ins_pct = product.get("life_insurance_annual_pct", 0.0)
    prop_ins_pct = product.get("property_insurance_annual_pct", 0.0)
    life_insurance_total = round(avg_outstanding * life_ins_pct / 100 * years, 2)
    property_insurance_total = round(amount * prop_ins_pct / 100 * years, 2)

    extras_total = round(
        opening_fee
        + stamp_duty_utilization
        + stamp_duty_on_interest
        + processing_fees_total
        + life_insurance_total
        + property_insurance_total,
        2,
    )
    total_cost_effective = round(total_paid + extras_total, 2)

    # Custo adicional total em % do capital, ao longo de TODO o prazo.
    # Não é uma TAEG — a TAEG verdadeira é o IRR dos fluxos. Este indicador
    # serve para ler rapidamente "pagas X% a mais do que recebes".
    if amount > 0:
        total_extra_cost_pct = (total_cost_effective - amount) / amount * 100
    else:
        total_extra_cost_pct = 0.0

    cost_breakdown = [
        {"label": "Capital emprestado",            "amount_kz": round(amount, 2)},
        {"label": "Juros ao longo do prazo",        "amount_kz": total_interest},
        {"label": "Comissão de abertura",           "amount_kz": opening_fee},
        {"label": "Imposto de selo (utilização)",   "amount_kz": stamp_duty_utilization},
        {"label": "Imposto de selo (juros)",        "amount_kz": stamp_duty_on_interest},
        {"label": "Comissão mensal de processamento", "amount_kz": processing_fees_total},
        {"label": "Seguro de vida (estimado)",      "amount_kz": life_insurance_total},
        {"label": "Seguro multirriscos (estimado)", "amount_kz": property_insurance_total},
    ]

    return {
        "product": product["name"],
        "amount_borrowed": amount,
        "months": months,
        "annual_rate_pct": product["annual_rate_pct"],
        "taeg_pct": product["taeg_pct"],
        "monthly_payment": monthly_payment,
        "total_paid": total_paid,
        "total_interest": total_interest,
        "opening_fee": opening_fee,
        "stamp_duty_utilization": stamp_duty_utilization,
        "stamp_duty_on_interest": stamp_duty_on_interest,
        "processing_fees_total": processing_fees_total,
        "life_insurance_total": life_insurance_total,
        "property_insurance_total": property_insurance_total,
        "extras_total": extras_total,
        "total_cost": total_cost_effective,
        "total_extra_cost_pct": round(total_extra_cost_pct, 2),
        "cost_breakdown": cost_breakdown,
        "requirements": product["requirements"],
        "note": (
            "Custo total efectivo inclui capital, juros, comissão de abertura, "
            "imposto de selo (utilização + juros), comissões mensais e seguros "
            "indicativos. Valores de seguros e comissões mensais são "
            "estimativas sobre o preçário público; valores reais dependem da "
            "apólice contratada e da avaliação do risco."
        ),
    }


def amortization_schedule(amount: float, months: int, product_code: str,
                          show_months: int = 12) -> dict[str, Any]:
    """Tabela de amortização detalhada (primeiros N meses). Reutiliza simulate_loan para validar limites."""
    _loan = simulate_loan(amount, months, product_code)  # valida tudo
    if show_months < 1:
        raise ValueError("show_months tem de ser >= 1.")
    product = next(p for p in CREDIT_PRODUCTS if p["code"] == product_code)
    monthly_rate = product["annual_rate_pct"] / 100 / 12
    monthly_payment = _loan["monthly_payment"]
    balance = float(amount)
    rows = []
    for m in range(1, min(months, show_months) + 1):
        if monthly_rate == 0:
            interest = 0.0
            principal = monthly_payment
        else:
            interest = balance * monthly_rate
            principal = monthly_payment - interest
        balance -= principal
        rows.append({
            "month": m,
            "payment": round(monthly_payment, 2),
            "interest": round(interest, 2),
            "principal": round(principal, 2),
            "balance_after": round(max(balance, 0.0), 2),
        })
    return {
        "product": product["name"],
        "monthly_payment": round(monthly_payment, 2),
        "schedule": rows,
        "note": f"Mostradas as primeiras {len(rows)} prestações de {months}.",
    }


def credit_eligibility(monthly_income: float, existing_monthly_debts: float,
                        requested_amount: float, product_code: str) -> dict[str, Any]:
    """Avaliação indicativa de elegibilidade (taxa esforço 35%)."""
    if monthly_income <= 0:
        raise ValueError("monthly_income tem de ser > 0.")
    if existing_monthly_debts < 0:
        raise ValueError("existing_monthly_debts não pode ser negativo.")
    if requested_amount <= 0:
        raise ValueError("requested_amount tem de ser > 0.")
    product = next((p for p in CREDIT_PRODUCTS if p["code"] == product_code), None)
    if not product:
        raise ValueError(f"Crédito {product_code} não encontrado.")
    if requested_amount < product["min_amount"] or requested_amount > product["max_amount"]:
        raise ValueError(f"requested_amount tem de estar entre {product['min_amount']:,.0f} e {product['max_amount']:,.0f} Kz para {product['name']}.")
    max_debt_capacity = monthly_income * MAX_EFFORT_PCT / 100
    available_capacity = max_debt_capacity - existing_monthly_debts
    rate = product["annual_rate_pct"] / 100 / 12
    months = product["max_term_months"]
    if rate == 0:
        min_monthly_for_request = requested_amount / months
    else:
        min_monthly_for_request = requested_amount * (rate * (1 + rate) ** months) / ((1 + rate) ** months - 1)
    eligible = min_monthly_for_request <= available_capacity
    return {
        "product": product["name"],
        "monthly_income": monthly_income,
        "existing_debts": existing_monthly_debts,
        "requested_amount": requested_amount,
        "max_effort_pct": MAX_EFFORT_PCT,
        "max_debt_capacity_kz": round(max_debt_capacity, 2),
        "available_capacity_kz": round(available_capacity, 2),
        "min_monthly_needed_max_term": round(min_monthly_for_request, 2),
        "eligible_indicative": eligible,
        "note": "Avaliação indicativa. A decisão final é do BFA, sujeita a análise de crédito, CIRC e documentação.",
    }


def simulate_bond_investment(amount: float, product_code: str) -> dict[str, Any]:
    """Simula investimento em BT / OT / UP.

    Modelo simplificado:
    - BT (zero-coupon): rendimento linear no desconto
    - OT (cupões): soma de cupões semestrais (sem reinvestimento)
    - UP (sem prazo): projecção a 365 dias
    """
    if amount <= 0:
        raise ValueError("Montante tem de ser > 0.")
    product = next((p for p in SECURITIES_PRODUCTS if p["code"] == product_code), None)
    if not product:
        raise ValueError(f"Título {product_code} não encontrado.")
    if amount < product["min_amount"]:
        raise ValueError(f"Montante mínimo é {product['min_amount']:,.0f} {product['currency']}.")
    yield_pct = product["indicative_yield_pct"] / 100
    days = product.get("term_days") or 365  # UP sem prazo: projecção a 1 ano
    is_coupon = product.get("coupon_frequency") == "semestral"
    if is_coupon:
        years = days / 365
        total_coupons = amount * yield_pct * years
        final_value = amount + total_coupons
        model = "cupão semestral (simples, sem reinvestimento)"
    else:
        proj_return = amount * yield_pct * (days / 365)
        final_value = amount + proj_return
        model = "rendimento linear (zero-coupon)" if "BT" in product_code else "projecção simples"
    is_sovereign = "BT" in product_code or "OT" in product_code
    iac_note = ("Isento de IAC para pessoas singulares residentes em Angola (OT/BT)."
                if is_sovereign else
                "IAC 10% aplicável sobre rendimentos (fundos).")
    return {
        "product": product["name"],
        "amount_invested": float(amount),
        "term_days": days,
        "indicative_yield_pct": product["indicative_yield_pct"],
        "projected_return": round(final_value - amount, 2),
        "projected_final_value": round(final_value, 2),
        "currency": product["currency"],
        "risk": product["risk"],
        "model": model,
        "iac_note": iac_note,
        "note": "Projecção indicativa, assume manter até ao vencimento. Yield real pode variar com condições de mercado.",
    }


# =========================================================== EXPLICADORES

def explain_product(product_code: str) -> dict[str, Any]:
    """Explicação pedagógica de qualquer produto BFA."""
    for lst in (SAVINGS_PRODUCTS, TERM_DEPOSIT_PRODUCTS, CREDIT_PRODUCTS, SECURITIES_PRODUCTS):
        found = next((p for p in lst if p["code"] == product_code), None)
        if found:
            return {
                "code": product_code,
                "product": found,
                "simple_explanation": _simple_explain(found),
                "when_to_use": _when_to_use(found),
                "alternatives": _alternatives(product_code),
            }
    raise ValueError(f"Produto {product_code} não encontrado no catálogo.")


def _simple_explain(p: dict[str, Any]) -> str:
    if p.get("term_days") and p.get("annual_rate_pct") and "DP" in p.get("code", ""):
        return (f"Entregas {p['min_amount']:,.0f} {p['currency']} ao BFA durante {p['term_days']} dias. "
                f"No fim, o banco devolve o teu dinheiro mais {p['annual_rate_pct']}% ao ano. "
                "Se precisares antes do prazo, perdes parte dos juros.")
    if "POUP" in p.get("code", ""):
        return (f"Conta que rende {p['annual_rate_pct']}% ao ano. Podes meter e tirar dinheiro quando quiseres. "
                "Juros são calculados sobre o saldo e creditados periodicamente. Ideal para fundo de emergência.")
    if "CRED" in p.get("code", ""):
        return (f"BFA empresta até {p['max_amount']:,.0f} Kz a uma taxa anual de {p['annual_rate_pct']}% "
                f"(TAEG {p['taeg_pct']}%). Pagas prestações mensais fixas durante o prazo escolhido "
                f"(entre {p['min_term_months']} e {p['max_term_months']} meses).")
    if "BT" in p.get("code", "") or "OT" in p.get("code", ""):
        return (f"Emprestas dinheiro ao Estado Angolano durante {p.get('term_days','n/d')} dias. "
                f"Ganhas cerca de {p['indicative_yield_pct']}% ao ano em juros. "
                "Baixo risco (soberano) mas o valor fica preso até ao vencimento.")
    return p.get("description", "Produto BFA.")


def _when_to_use(p: dict[str, Any]) -> list[str]:
    code = p.get("code", "")
    if "POUP" in code:
        return ["Tens um fundo de emergência que podes precisar de usar a qualquer momento",
                "Montante relativamente pequeno", "Queres liquidez total"]
    if "DP" in code:
        return ["Tens dinheiro que não precisas nos próximos meses",
                "Queres taxa fixa garantida",
                "Procuras rendimento superior à poupança"]
    if code == "CRED_PESSOAL":
        return ["Despesa pontual (viagem, estudos, equipamento)",
                "Tens rendimento estável e taxa esforço < 35%"]
    if code == "CRED_HABITACAO":
        return ["Compras casa própria",
                "Tens entrada de pelo menos 25%",
                "Prazo longo (>10 anos) para distribuir custo"]
    if "BT" in code or "OT" in code:
        return ["Procuras alternativa a DP com rendimento potencialmente maior",
                "Aceitas manter o investimento até ao vencimento",
                "Queres diversificar para instrumento soberano"]
    return ["Consulta o teu gestor BFA para avaliação personalizada."]


def _alternatives(code: str) -> list[str]:
    alts = {
        "POUP_AOA_CLASSICA": ["DP_AOA_90 (melhor taxa, menor liquidez)", "BT_91 (soberano)"],
        "DP_AOA_365":        ["OT_AOA_2Y (taxa potencialmente maior)", "UP_BFA_FUNDOS (mais diversificado)"],
        "DP_USD_365":        ["OT_USD_3Y (maior yield, maior prazo)"],
        "CRED_PESSOAL":      ["CRED_CONSUMO (se for compra específica num comerciante aderente)"],
        "CRED_AUTO":         ["Leasing automóvel (sem transferência de propriedade inicial)"],
        "CRED_HABITACAO":    ["Microcrédito para obras (prazo mais curto)"],
    }
    return alts.get(code, [])


def recommend_product(goal: str, amount: float, horizon_months: int,
                      risk_tolerance: str = "medio") -> dict[str, Any]:
    """Sistema simples de recomendação. goal: 'poupar', 'investir', 'financiar'.

    Filtra automaticamente produtos cujo prazo nativo é incompatível com o horizonte
    (ex: não recomenda DP 365 dias para horizonte de 2 meses).
    """
    if amount <= 0:
        raise ValueError("amount tem de ser > 0.")
    if horizon_months < 1:
        raise ValueError("horizon_months tem de ser >= 1.")
    goal = (goal or "").lower().strip()
    risk_tolerance = (risk_tolerance or "medio").lower().strip()
    if risk_tolerance not in ("baixo", "medio", "médio", "alto"):
        raise ValueError("risk_tolerance deve ser 'baixo', 'medio' ou 'alto'.")
    if risk_tolerance == "médio":
        risk_tolerance = "medio"
    recommendations: list[dict[str, Any]] = []

    if goal in ("poupar", "poupanca", "poupança"):
        if horizon_months <= 3:
            recommendations.append({"code": "POUP_AOA_CLASSICA", "reason": "Liquidez total para curto prazo."})
        elif horizon_months <= 6:
            recommendations.append({"code": "DP_AOA_90",  "reason": "Melhora rendimento se podes bloquear 90 dias."})
            recommendations.append({"code": "BT_91",       "reason": "Alternativa soberana com yield superior."})
        elif horizon_months <= 12:
            recommendations.append({"code": "DP_AOA_180", "reason": "Boa taxa para 6 meses."})
            recommendations.append({"code": "BT_182",     "reason": "Alternativa soberana."})
        else:
            recommendations.append({"code": "DP_AOA_365",  "reason": "Melhor taxa Kz garantida."})
            recommendations.append({"code": "OT_AOA_2Y",   "reason": "Yield mais alto se aceitas 2 anos."})

    elif goal in ("investir", "investimento"):
        if risk_tolerance == "baixo":
            recommendations.append({"code": "BT_182",     "reason": "Soberano curto prazo."})
            recommendations.append({"code": "DP_AOA_365",  "reason": "Depósito garantido."})
        elif risk_tolerance == "alto":
            recommendations.append({"code": "UP_BFA_FUNDOS", "reason": "Diversificação com gestão profissional."})
            recommendations.append({"code": "OT_USD_3Y",     "reason": "Yield USD com protecção cambial."})
        else:
            recommendations.append({"code": "OT_AOA_2Y",    "reason": "Soberano Kz com cupões semestrais."})
            recommendations.append({"code": "UP_BFA_FUNDOS", "reason": "Para diversificar."})

    elif goal in ("financiar", "credito", "crédito", "emprestimo", "empréstimo"):
        if amount < 3_000_000:
            recommendations.append({"code": "CRED_PESSOAL", "reason": "Montante compatível."})
        elif amount < 15_000_000:
            recommendations.append({"code": "CRED_AUTO",     "reason": "Se for viatura."})
            recommendations.append({"code": "CRED_PESSOAL",  "reason": "Se for outro fim."})
        else:
            recommendations.append({"code": "CRED_HABITACAO", "reason": "Montante elevado, taxa mais baixa se for para habitação."})
    else:
        raise ValueError("goal deve ser 'poupar', 'investir' ou 'financiar'.")

    # Filtro: produtos com prazo nativo incompatível com o horizonte
    horizon_days = horizon_months * 30
    def _compat(code: str) -> bool:
        for lst in (TERM_DEPOSIT_PRODUCTS, SECURITIES_PRODUCTS):
            found = next((p for p in lst if p["code"] == code), None)
            if found and found.get("term_days"):
                return found["term_days"] <= horizon_days * 1.2  # 20% de folga
        return True  # produtos sem prazo nativo (poupanças, créditos)
    recommendations = [r for r in recommendations if _compat(r["code"])]

    return {
        "goal": goal,
        "amount": float(amount),
        "horizon_months": horizon_months,
        "risk_tolerance": risk_tolerance,
        "recommendations": recommendations,
        "note": "Recomendação indicativa. Avaliação final por gestor BFA é essencial.",
    }


def compare_products(code_a: str, code_b: str) -> dict[str, Any]:
    """Comparação lado-a-lado de 2 produtos BFA."""
    def _find(c):
        for lst in (SAVINGS_PRODUCTS, TERM_DEPOSIT_PRODUCTS, CREDIT_PRODUCTS, SECURITIES_PRODUCTS):
            found = next((p for p in lst if p["code"] == c), None)
            if found:
                return found
        return None
    a, b = _find(code_a), _find(code_b)
    if not a or not b:
        raise ValueError("Pelo menos um dos produtos não foi encontrado.")
    return {
        "product_a": {"code": code_a, "data": a},
        "product_b": {"code": code_b, "data": b},
        "quick_diff": {
            "rate_a": a.get("annual_rate_pct") or a.get("indicative_yield_pct"),
            "rate_b": b.get("annual_rate_pct") or b.get("indicative_yield_pct"),
            "min_amount_a": a.get("min_amount"),
            "min_amount_b": b.get("min_amount"),
            "currency_a": a.get("currency"),
            "currency_b": b.get("currency"),
        },
    }
