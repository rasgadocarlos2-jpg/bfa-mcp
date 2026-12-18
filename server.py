#!/usr/bin/env python3
"""BFA MCP (scaffold).

Servidor MCP para o Banco de Fomento Angola (BFA), 2º maior banco de Angola
em lucros (2024), ~3M clientes, 194 balcões.

> AVISO DE SEGURANÇA
> Este servidor NÃO executa operações bancárias reais. Toda a interacção é
> SIMULAÇÃO baseada em informação pública do BFA (preçário v71, BFA Net,
> BFA App 2.0). Dinheiro, cartões e contas reais nunca são tocados.
> Para operações reais, usar os canais oficiais do BFA.

O BFA ainda não publica API para parceiros. Este repositório é um convite
aberto ao banco para colaboração oficial.

Contacto: rasgadocarlos2@gmail.com
"""
from __future__ import annotations

import os

from mcp.server.fastmcp import FastMCP

import products as prod
import storage
from bfa_client import (
    CLIENT_MODE,
    account_balance,
    account_statement,
    card_details,
    fx_rates,
    fx_simulate,
    list_accounts,
    list_branches,
    list_cards,
    list_fees,
    list_payment_services,
    mobile_operators,
)

mcp = FastMCP("bfa")

DEFAULT_LAT = float(os.getenv("BFA_DEFAULT_LAT", "-8.814"))
DEFAULT_LNG = float(os.getenv("BFA_DEFAULT_LNG", "13.233"))


# ---------------------------------------------------------------------
# Perfil de exposição de ferramentas
# ---------------------------------------------------------------------
# BFA_PROFILE=copilot  -> expõe apenas Grupo A (17 ferramentas de simulação,
#                        preçário, câmbio, rede e aconselhamento). Pensado
#                        para pilotos em áreas comerciais / balcão / call
#                        center, sem qualquer ferramenta que simule core
#                        banking (contas, transferências, cartões, pagamentos,
#                        salários).
# BFA_PROFILE=full     -> expõe as 34 ferramentas (default; preserva
#                        comportamento do scaffold completo).
BFA_PROFILE = os.getenv("BFA_PROFILE", "full").lower()

# Grupo B: ferramentas que simulam leituras/escritas de core banking.
# Permanecem dormentes em modo copilot até existir integração oficial (Fase 2).
_FULL_ONLY_TOOLS = frozenset({
    "bfa_list_accounts",
    "bfa_account_balance",
    "bfa_account_statement",
    "bfa_transfer_internal",
    "bfa_transfer_external",
    "bfa_transfer_kwik",
    "bfa_transfer_international",
    "bfa_list_simulated_transfers",
    "bfa_list_cards",
    "bfa_card_details",
    "bfa_cardless_withdrawal",
    "bfa_pay_service",
    "bfa_list_payment_services",
    "bfa_mobile_recharge",
    "bfa_prepare_salary_batch",
    "bfa_list_salary_batches",
})


def _tool():
    """Decorador que regista a ferramenta MCP de acordo com BFA_PROFILE.

    Em modo copilot, as ferramentas de core banking simulado (`_FULL_ONLY_TOOLS`)
    não são registadas — a função fica definida no módulo mas invisível ao
    cliente MCP. Em modo full, todas são registadas.
    """
    def wrap(fn):
        if BFA_PROFILE == "copilot" and fn.__name__ in _FULL_ONLY_TOOLS:
            return fn
        return mcp.tool()(fn)
    return wrap


def _warn() -> str:
    if CLIENT_MODE == "mock":
        return ("MODO MOCK: dados de demonstração baseados em informação pública do BFA. "
                "Nenhuma operação real é executada. Para operações reais, usar BFA Net ou BFA App.")
    return ""


def _fmt_kz(v) -> str:
    try:
        return f"{float(v):,.2f} Kz".replace(",", "X").replace(".", ",").replace("X", ".")
    except Exception:
        return f"{v} Kz"


def _fmt(v, cur) -> str:
    if cur == "AOA":
        return _fmt_kz(v)
    try:
        return f"{float(v):,.2f} {cur}"
    except Exception:
        return f"{v} {cur}"


def _prefix(lines: list[str]) -> list[str]:
    w = _warn()
    return ([w, ""] + lines) if w else lines


# =====================================================================
# CONTAS & SALDOS
# =====================================================================

@_tool()
async def bfa_list_accounts(scope: str = "particulares") -> str:
    """Lista contas do cliente: ordem, USD, subcontas. Scope = 'particulares' ou 'empresas'."""
    if scope not in ("particulares", "empresas"):
        raise ValueError("scope deve ser 'particulares' ou 'empresas'.")
    results = await list_accounts(scope)
    if not results:
        return "Nenhuma conta encontrada."
    lines = [f"Contas BFA ({scope}, {len(results)}):"]
    for a in results:
        lines.append(f"- [{a['iban']}] {a['type']} | Saldo: {_fmt(a['balance'], a['currency'])} | Disp: {_fmt(a['available'], a['currency'])} | {a['status']}")
    return "\n".join(_prefix(lines))


@_tool()
async def bfa_account_balance(iban: str) -> str:
    """Saldo e disponível de uma conta específica por IBAN."""
    a = await account_balance(iban)
    if not a:
        return f"Conta {iban} não encontrada."
    lines = [
        f"Conta {iban}",
        f"- Tipo: {a['type']}",
        f"- Saldo: {_fmt(a['balance'], a['currency'])}",
        f"- Disponível: {_fmt(a['available'], a['currency'])}",
        f"- Estado: {a['status']}",
    ]
    return "\n".join(_prefix(lines))


@_tool()
async def bfa_account_statement(iban: str, days: int = 30, limit: int = 20) -> str:
    """Extracto de movimentos recentes de uma conta (BFA Net/App) — últimos N dias, até limit movimentos."""
    txs = await account_statement(iban, days, limit)
    if not txs:
        return f"Sem movimentos na conta {iban}."
    lines = [f"Extracto {iban} (últimos {days} dias, {len(txs)} movimentos):"]
    for t in txs:
        sign = "+" if t["amount"] >= 0 else ""
        lines.append(f"- {t['date']} | {t['desc']:<40} | {sign}{_fmt(t['amount'], t['currency'])} | saldo após: {_fmt(t['balance_after'], t['currency'])}")
    return "\n".join(_prefix(lines))


# =====================================================================
# TRANSFERÊNCIAS (SIMULAÇÃO APENAS)
# =====================================================================

@_tool()
async def bfa_transfer_internal(from_iban: str, to_iban: str, amount: float, description: str = "") -> str:
    """SIMULA transferência entre contas BFA (grátis). Não executa de facto."""
    sim = storage.simulate_transfer(from_iban, to_iban, amount, "AOA", "internal", description)
    lines = [
        f"[SIMULAÇÃO] Transferência interna BFA {sim['id']}",
        f"- De: {from_iban}",
        f"- Para: {to_iban}",
        f"- Montante: {_fmt_kz(amount)}",
        f"- Comissão: {_fmt_kz(sim['fee_kz'])} (grátis entre contas BFA)",
        f"- Descrição: {description or '-'}",
        f"- AVISO: {sim['note']}",
    ]
    return "\n".join(_prefix(lines))


@_tool()
async def bfa_transfer_external(from_iban: str, to_iban: str, amount: float, description: str = "") -> str:
    """SIMULA transferência para outro banco em Kz (comissão 1.500 Kz). Não executa."""
    sim = storage.simulate_transfer(from_iban, to_iban, amount, "AOA", "external", description)
    lines = [
        f"[SIMULAÇÃO] Transferência externa {sim['id']}",
        f"- De: {from_iban} (BFA)",
        f"- Para: {to_iban} (outro banco)",
        f"- Montante: {_fmt_kz(amount)}",
        f"- Comissão: {_fmt_kz(sim['fee_kz'])}",
        f"- Total a debitar: {_fmt_kz(sim['total_debit_kz'])}",
        f"- AVISO: {sim['note']}",
    ]
    return "\n".join(_prefix(lines))


@_tool()
async def bfa_transfer_kwik(from_iban: str, to_phone_or_iban: str, amount: float) -> str:
    """SIMULA transferência instantânea KWiK (telefone ou IBAN). Não executa."""
    sim = storage.simulate_transfer(from_iban, to_phone_or_iban, amount, "AOA", "kwik", "KWiK")
    lines = [
        f"[SIMULAÇÃO] KWiK {sim['id']}",
        f"- De: {from_iban}",
        f"- Para: {to_phone_or_iban}",
        f"- Montante: {_fmt_kz(amount)}",
        f"- Comissão: {_fmt_kz(sim['fee_kz'])}",
        "- ETA: instantânea",
        f"- AVISO: {sim['note']}",
    ]
    return "\n".join(_prefix(lines))


@_tool()
async def bfa_transfer_international(from_iban: str, to_swift: str, to_iban_or_account: str,
                                     amount_usd: float, beneficiary: str) -> str:
    """SIMULA transferência internacional via SWIFT em USD (comissão 15.000 Kz). Não executa."""
    sim = storage.simulate_transfer(from_iban, f"SWIFT:{to_swift}/{to_iban_or_account}",
                                    amount_usd, "USD", "international", beneficiary)
    lines = [
        f"[SIMULAÇÃO] Transferência internacional {sim['id']}",
        f"- De: {from_iban} (BFA)",
        f"- Para: {to_swift} / {to_iban_or_account}",
        f"- Beneficiário: {beneficiary}",
        f"- Montante: {amount_usd:.2f} USD",
        f"- Comissão BFA: {_fmt_kz(sim['fee_kz'])}",
        "- Nota: parceria Citibank (único banco angolano com correspondência directa) pode reduzir intermediários.",
        f"- AVISO: {sim['note']}",
    ]
    return "\n".join(_prefix(lines))


@_tool()
async def bfa_list_simulated_transfers(limit: int = 10) -> str:
    """Lista transferências simuladas durante esta sessão/dias."""
    sims = storage.list_simulations(limit)
    if not sims:
        return "Sem simulações registadas."
    lines = [f"Simulações ({len(sims)}):"]
    for s in sims:
        lines.append(f"- [{s['id']}] {s['kind']:<13} {_fmt(s['amount'], s['currency'])} | {s['from_iban']} -> {s['to_iban']}")
    return "\n".join(_prefix(lines))


# =====================================================================
# CARTÕES
# =====================================================================

@_tool()
async def bfa_list_cards() -> str:
    """Lista cartões (Multicaixa Bluecard, VISA Classic/Gold) com limites e estado."""
    cards = await list_cards()
    lines = [f"Cartões BFA ({len(cards)}):"]
    for c in cards:
        lines.append(f"- [{c['id']}] {c['type']} {c['number_masked']} | diário {_fmt_kz(c['limit_daily'])} | mensal {_fmt_kz(c['limit_monthly'])} | {c['status']} | val {c['expiry']}")
    return "\n".join(_prefix(lines))


@_tool()
async def bfa_card_details(card_id: str) -> str:
    """Detalhes de um cartão (limites, validade, estado)."""
    c = await card_details(card_id)
    if not c:
        return f"Cartão {card_id} não encontrado."
    lines = [
        f"Cartão {c['id']} — {c['type']}",
        f"- Número: {c['number_masked']}",
        f"- Validade: {c['expiry']}",
        f"- Limite diário: {_fmt_kz(c['limit_daily'])}",
        f"- Limite mensal: {_fmt_kz(c['limit_monthly'])}",
        f"- Estado: {c['status']}",
    ]
    return "\n".join(_prefix(lines))


# =====================================================================
# MULTICAIXA / PAGAMENTOS / LEVANTAMENTOS SEM CARTÃO
# =====================================================================

@_tool()
async def bfa_cardless_withdrawal(amount_kz: float, from_iban: str) -> str:
    """SIMULA geração de código Multicaixa para levantamento sem cartão (função da BFA App)."""
    item = storage.generate_cardless_withdrawal(amount_kz, from_iban)
    lines = [
        f"[SIMULAÇÃO] Levantamento sem cartão {item['id']}",
        f"- Código: {item['code']} (expira em {item['expires_in_min']} min)",
        f"- Montante: {_fmt_kz(amount_kz)}",
        f"- Conta de débito: {from_iban}",
        "- Como usar (regra Multicaixa): num ATM, Serviços > Levantamento sem cartão > inserir código.",
        f"- AVISO: {item['note']}",
    ]
    return "\n".join(_prefix(lines))


@_tool()
async def bfa_pay_service(service_code: str, reference: str, amount_kz: float, from_iban: str) -> str:
    """SIMULA pagamento por referência Multicaixa (EDEL, ENDE, Unitel, AGT, INSS, TV Cabo)."""
    svcs = await list_payment_services()
    svc = next((s for s in svcs if s["code"] == service_code), None)
    if not svc:
        return f"Código de serviço {service_code} não encontrado. Usa bfa_list_payment_services."
    sim = storage.simulate_transfer(from_iban, f"MC:{service_code}/{reference}", amount_kz, "AOA", "internal",
                                    f"PAG {svc['name']}")
    lines = [
        f"[SIMULAÇÃO] Pagamento {sim['id']}",
        f"- Serviço: {svc['name']} ({service_code})",
        f"- Referência: {reference}",
        f"- Montante: {_fmt_kz(amount_kz)}",
        f"- Conta débito: {from_iban}",
        f"- AVISO: {sim['note']}",
    ]
    return "\n".join(_prefix(lines))


@_tool()
async def bfa_list_payment_services() -> str:
    """Códigos de serviços pagáveis via referência Multicaixa (EDEL, ENDE, Unitel, AGT, etc)."""
    svcs = await list_payment_services()
    lines = [f"Serviços pagáveis ({len(svcs)}):"]
    for s in svcs:
        lines.append(f"- [{s['code']}] {s['name']}")
    return "\n".join(_prefix(lines))


@_tool()
async def bfa_mobile_recharge(phone_number: str, operator: str, amount_kz: float) -> str:
    """SIMULA carregamento de telemóvel (Unitel, Africell, Movicel)."""
    ops = await mobile_operators()
    if operator not in ops:
        return f"Operador '{operator}' não suportado. Disponíveis: {', '.join(ops)}"
    item = storage.simulate_mobile_recharge(phone_number, operator, amount_kz)
    lines = [
        f"[SIMULAÇÃO] Carregamento {item['id']}",
        f"- Operador: {operator}",
        f"- Nº: {phone_number}",
        f"- Montante: {_fmt_kz(amount_kz)}",
        f"- AVISO: {item['note']}",
    ]
    return "\n".join(_prefix(lines))


# =====================================================================
# CÂMBIO
# =====================================================================

@_tool()
async def bfa_fx_rates(pair: str | None = None) -> str:
    """Cotações BFA de divisas (USD/AOA, EUR/AOA, ZAR/AOA, GBP/AOA). pair opcional ex. 'USD_AOA'."""
    rates = await fx_rates(pair)
    lines = ["Cotações BFA (indicativas):"]
    for p, r in rates.items():
        lines.append(f"- {p}: compra {r['buy']:.2f} | venda {r['sell']:.2f} | média {r['mid']:.2f}")
    return "\n".join(_prefix(lines))


@_tool()
async def bfa_fx_simulate(from_currency: str, to_currency: str, amount: float) -> str:
    """Simula conversão cambial. Ex: AOA -> USD de 500.000 Kz."""
    r = await fx_simulate(from_currency, to_currency, amount)
    lines = [
        f"Conversão {from_currency.upper()} -> {to_currency.upper()}",
        f"- Montante origem: {amount:.2f} {from_currency.upper()}",
        f"- Taxa aplicada: {r['rate']:.4f}",
        f"- Montante destino: {r['amount_to']:.2f} {to_currency.upper()}",
        f"- Imposto de selo (0,1%): {_fmt_kz(r['stamp_duty_kz'])}",
        f"- Comissão: {_fmt_kz(r['fee_kz'])}",
    ]
    return "\n".join(_prefix(lines))


# =====================================================================
# PREÇÁRIO / COMISSÕES
# =====================================================================

@_tool()
async def bfa_list_fees(category: str | None = None) -> str:
    """Comissões do preçário BFA (versão e data de entrada em vigor em `bfa_tariff_info`). Filtra por palavra-chave: 'transfer','card','withdraw','account','statement'."""
    import tariff
    fees = await list_fees(category)
    if not fees:
        return "Sem comissões encontradas com esse filtro."
    lines = [f"Preçário BFA {tariff.VERSION} ({len(fees)} itens, em vigor desde {tariff.EFFECTIVE_FROM}):"]
    for v in fees.values():
        lines.append(f"- {v['desc']}: {_fmt_kz(v['fee_kz'])}")
    return "\n".join(_prefix(lines))


@_tool()
async def bfa_tariff_info() -> str:
    """Versão do preçário carregado + data de entrada em vigor + contagens por categoria + fonte oficial.

    Utilitário de auditoria: permite à equipa de produto ou compliance verificar
    com que versão do preçário BFA o Copiloto está a responder antes de validar
    recomendações.
    """
    import tariff
    info = tariff.info()
    lines = [
        f"Preçário BFA {info['version']} (em vigor desde {info['effective_from']}).",
        f"Fonte: {info['source']}",
    ]
    if info["source_url"]:
        lines.append(f"URL: {info['source_url']}")
    c = info["counts"]
    lines.append("")
    lines.append(f"Comissões: {c['fees']} | Pares cambiais: {c['fx_pairs']}")
    lines.append(f"Poupanças: {c['savings_products']} | DP: {c['term_deposit_products']}")
    lines.append(f"Crédito: {c['credit_products']} | Títulos: {c['securities_products']}")
    return "\n".join(_prefix(lines))


# =====================================================================
# REDE / BALCÕES
# =====================================================================

@_tool()
async def bfa_list_branches(
    latitude: float = DEFAULT_LAT,
    longitude: float = DEFAULT_LNG,
    region: str | None = None,
    has_private_banking: bool = False,
    limit: int = 10,
) -> str:
    """Balcões BFA (de 194 nacionais). Filtros por região e Private Banking."""
    results = await list_branches(latitude, longitude, region, has_private_banking, limit)
    if not results:
        return "Nenhum balcão encontrado com estes filtros."
    lines = [f"Balcões BFA ({len(results)}):"]
    for b in results:
        tags = []
        if b.get("has_atm"):
            tags.append("ATM")
        if b.get("has_private_banking"):
            tags.append("Private")
        tag = f" [{', '.join(tags)}]" if tags else ""
        lines.append(f"- {b['name']} ({b['city']}) {b['hours']}{tag} - {b['address']}")
    return "\n".join(_prefix(lines))


# =====================================================================
# EMPRESAS — LOTE SALÁRIOS
# =====================================================================

@_tool()
async def bfa_prepare_salary_batch(from_iban: str, employees_json: str) -> str:
    """SIMULA preparação de lote de salários (BFA Net Empresas). employees_json = '[{\"name\":\"X\",\"iban\":\"...\",\"amount\":500000}, ...]'."""
    import json
    try:
        items = json.loads(employees_json)
    except Exception as e:
        return f"employees_json inválido: {e}"
    batch = storage.prepare_salary_batch(from_iban, items)
    lines = [
        f"[SIMULAÇÃO] Lote salários {batch['id']}",
        f"- Conta débito: {from_iban}",
        f"- Funcionários: {batch['count']}",
        f"- Total líquido: {_fmt_kz(batch['total_kz'])}",
        f"- Comissões estimadas: {_fmt_kz(batch['fee_kz'])}",
        f"- AVISO: {batch['note']}",
    ]
    return "\n".join(_prefix(lines))


@_tool()
async def bfa_list_salary_batches(limit: int = 10) -> str:
    """Lista lotes de salários simulados (empresas)."""
    batches = storage.list_salary_batches(limit)
    if not batches:
        return "Sem lotes preparados."
    lines = [f"Lotes de salários ({len(batches)}):"]
    for b in batches:
        lines.append(f"- [{b['id']}] {b['count']} func. | {_fmt_kz(b['total_kz'])} | {b['from_iban']}")
    return "\n".join(_prefix(lines))


# =====================================================================
# POUPANÇA
# =====================================================================

@_tool()
async def bfa_list_savings_products() -> str:
    """Catálogo de contas poupança BFA (Clássica, Infantil, USD) com taxas e requisitos."""
    lines = [f"Poupanças BFA ({len(prod.SAVINGS_PRODUCTS)}):"]
    for p in prod.SAVINGS_PRODUCTS:
        lines.append(f"- [{p['code']}] {p['name']} | {p['annual_rate_pct']}%/ano | min {p['min_amount']:,.0f} {p['currency']} | cap. {p['capitalization']}")
        lines.append(f"    {p['description']}")
    return "\n".join(_prefix(lines))


@_tool()
async def bfa_simulate_savings_growth(initial_amount: float, monthly_contribution: float,
                                      months: int, product_code: str = "POUP_AOA_CLASSICA") -> str:
    """Projecta crescimento de poupança com juros compostos mensais + contribuições mensais."""
    r = prod.simulate_savings_growth(initial_amount, monthly_contribution, months, product_code)
    lines = [
        f"Simulação Poupança — {r['product']}",
        f"- Inicial: {r['initial']:,.2f} {r['currency']}",
        f"- Contribuição mensal: {r['monthly_contribution']:,.2f} {r['currency']}",
        f"- Prazo: {r['months']} meses",
        f"- Taxa: {r['effective_annual_rate_pct']}%/ano",
        f"- Total contribuído: {r['total_contributed']:,.2f} {r['currency']}",
        f"- Juros brutos: {r['gross_interest']:,.2f} {r['currency']}",
        f"- IAC (imposto): {r['iac_tax']:,.2f} {r['currency']}",
        f"- Juros líquidos: {r['interest_earned']:,.2f} {r['currency']}",
        f"- SALDO FINAL: {r['final_balance']:,.2f} {r['currency']}",
    ]
    return "\n".join(_prefix(lines))


# =====================================================================
# DEPÓSITOS A PRAZO
# =====================================================================

@_tool()
async def bfa_list_term_deposits() -> str:
    """Catálogo de DPs BFA (90 / 180 / 365 dias, Kz e USD) com taxas."""
    lines = [f"Depósitos a Prazo BFA ({len(prod.TERM_DEPOSIT_PRODUCTS)}):"]
    for p in prod.TERM_DEPOSIT_PRODUCTS:
        lines.append(f"- [{p['code']}] {p['name']} | {p['annual_rate_pct']}%/ano | {p['term_days']} dias | min {p['min_amount']:,.0f} {p['currency']}")
    return "\n".join(_prefix(lines))


@_tool()
async def bfa_simulate_term_deposit(amount: float, product_code: str,
                                    early_withdraw_days: int | None = None) -> str:
    """Simula um DP: juros no vencimento + penalização em caso de levantamento antecipado."""
    r = prod.simulate_term_deposit(amount, product_code, early_withdraw_days)
    lines = [
        f"Simulação DP — {r['product']}",
        f"- Depositado: {r['amount_deposited']:,.2f} {r['currency']}",
        f"- Prazo: {r['term_days']} dias a {r['annual_rate_pct']}%/ano",
        f"- Juros brutos: {r['gross_interest']:,.2f} {r['currency']}",
        f"- IAC (imposto): {r['iac_tax']:,.2f} {r['currency']}",
        f"- Juros líquidos: {r['net_interest_at_maturity']:,.2f} {r['currency']}",
        f"- TOTAL no vencimento: {r['total_at_maturity']:,.2f} {r['currency']}",
    ]
    if "early_withdraw" in r:
        ew = r["early_withdraw"]
        lines.extend([
            "",
            f"Se levantares aos {ew['days']} dias:",
            f"- Juros parciais: {ew['gross_interest_partial']:,.2f}",
            f"- Penalização: -{ew['penalty']:,.2f}",
            f"- Devolvido: {ew['total_returned']:,.2f} {r['currency']}",
        ])
    return "\n".join(_prefix(lines))


# =====================================================================
# CRÉDITO
# =====================================================================

@_tool()
async def bfa_list_credit_products() -> str:
    """Catálogo de créditos BFA (Pessoal, Auto, Habitação, Consumo, Tesouraria Empresas)."""
    lines = [f"Créditos BFA ({len(prod.CREDIT_PRODUCTS)}):"]
    for p in prod.CREDIT_PRODUCTS:
        lines.append(f"- [{p['code']}] {p['name']}")
        lines.append(f"    Fim: {p['purpose']}")
        lines.append(f"    {p['min_amount']:,.0f} a {p['max_amount']:,.0f} Kz | {p['min_term_months']}-{p['max_term_months']} meses | {p['annual_rate_pct']}%/ano (TAEG {p['taeg_pct']}%)")
    return "\n".join(_prefix(lines))


@_tool()
async def bfa_simulate_loan(amount: float, months: int, product_code: str) -> str:
    """Simula crédito com prestação constante. Devolve prestação mensal, juros,
    breakdown completo de custos (comissão de abertura, imposto de selo,
    comissões mensais, seguros) e custo total efectivo com TAEG recalculada."""
    r = prod.simulate_loan(amount, months, product_code)
    lines = [
        f"Simulação Crédito — {r['product']}",
        f"- Capital: {r['amount_borrowed']:,.2f} Kz",
        f"- Prazo: {r['months']} meses",
        f"- Taxa nominal: {r['annual_rate_pct']}%/ano | TAEG preçário: {r['taeg_pct']}%",
        f"- PRESTAÇÃO MENSAL: {r['monthly_payment']:,.2f} Kz",
        "",
        "Breakdown do custo total:",
    ]
    for row in r["cost_breakdown"]:
        if row["amount_kz"] == 0:
            continue
        lines.append(f"  - {row['label']}: {row['amount_kz']:,.2f} Kz")
    lines += [
        "",
        f"- CUSTO TOTAL EFECTIVO: {r['total_cost']:,.2f} Kz",
        f"- Custo adicional sobre capital: {r['total_extra_cost_pct']:.2f}% ao longo do prazo",
        "",
        r["note"],
        "",
        "Requisitos:",
    ] + [f"  - {req}" for req in r["requirements"]]
    return "\n".join(_prefix(lines))


@_tool()
async def bfa_amortization_schedule(amount: float, months: int, product_code: str,
                                    show_months: int = 12) -> str:
    """Tabela de amortização detalhada (capital vs juros em cada prestação)."""
    r = prod.amortization_schedule(amount, months, product_code, show_months)
    lines = [
        f"Tabela de amortização — {r['product']}",
        f"Prestação mensal: {r['monthly_payment']:,.2f} Kz",
        "",
        f"{'Mês':>4} | {'Prestação':>14} | {'Juros':>14} | {'Capital':>14} | {'Saldo após':>16}",
        "-" * 70,
    ]
    for row in r["schedule"]:
        lines.append(f"{row['month']:>4} | {row['payment']:>14,.2f} | {row['interest']:>14,.2f} | {row['principal']:>14,.2f} | {row['balance_after']:>16,.2f}")
    lines.append("")
    lines.append(r["note"])
    return "\n".join(_prefix(lines))


@_tool()
async def bfa_credit_eligibility(monthly_income_kz: float, existing_monthly_debts_kz: float,
                                 requested_amount_kz: float, product_code: str) -> str:
    """Avaliação indicativa de elegibilidade para crédito (taxa esforço 35%)."""
    r = prod.credit_eligibility(monthly_income_kz, existing_monthly_debts_kz, requested_amount_kz, product_code)
    status = "ELEGÍVEL (indicativo)" if r["eligible_indicative"] else "NÃO ELEGÍVEL (indicativo)"
    lines = [
        f"Avaliação — {r['product']}",
        f"- Rendimento mensal: {r['monthly_income']:,.2f} Kz",
        f"- Dívidas mensais actuais: {r['existing_debts']:,.2f} Kz",
        f"- Capacidade máxima de endividamento ({r['max_effort_pct']}%): {r['max_debt_capacity_kz']:,.2f} Kz",
        f"- Capacidade disponível: {r['available_capacity_kz']:,.2f} Kz",
        f"- Prestação mínima no prazo máximo p/ {r['requested_amount']:,.0f} Kz: {r['min_monthly_needed_max_term']:,.2f} Kz",
        f"- RESULTADO: {status}",
        "",
        r["note"],
    ]
    return "\n".join(_prefix(lines))


# =====================================================================
# TÍTULOS / INVESTIMENTO
# =====================================================================

@_tool()
async def bfa_list_securities() -> str:
    """Catálogo de títulos disponíveis (BT, OT em Kz e USD, Unidades de Participação BFA)."""
    lines = [f"Títulos / Investimento BFA ({len(prod.SECURITIES_PRODUCTS)}):"]
    for p in prod.SECURITIES_PRODUCTS:
        term = f"{p['term_days']} dias" if p.get("term_days") else "sem prazo"
        lines.append(f"- [{p['code']}] {p['name']} | yield {p['indicative_yield_pct']}% | {term} | min {p['min_amount']:,.0f} {p['currency']} | risco: {p['risk']}")
    return "\n".join(_prefix(lines))


@_tool()
async def bfa_simulate_bond_investment(amount: float, product_code: str) -> str:
    """Simula investimento em BT, OT ou UP. Projecta rendimento no vencimento."""
    r = prod.simulate_bond_investment(amount, product_code)
    lines = [
        f"Simulação Investimento — {r['product']}",
        f"- Investido: {r['amount_invested']:,.2f} {r['currency']}",
        f"- Prazo: {r['term_days']} dias",
        f"- Yield indicativo: {r['indicative_yield_pct']}%/ano",
        f"- Rendimento projectado: {r['projected_return']:,.2f} {r['currency']}",
        f"- VALOR FINAL: {r['projected_final_value']:,.2f} {r['currency']}",
        f"- Risco: {r['risk']}",
        "",
        r["iac_note"],
    ]
    return "\n".join(_prefix(lines))


# =====================================================================
# EXPLICADORES / RECOMENDAÇÃO
# =====================================================================

@_tool()
async def bfa_explain_product(product_code: str) -> str:
    """Explicação pedagógica de qualquer produto BFA (poupança, DP, crédito, título)."""
    r = prod.explain_product(product_code)
    p = r["product"]
    lines = [
        f"Produto: {p.get('name')}  [{product_code}]",
        "",
        "COMO FUNCIONA:",
        f"  {r['simple_explanation']}",
        "",
        "QUANDO USAR:",
    ] + [f"  - {w}" for w in r["when_to_use"]]
    if r["alternatives"]:
        lines.append("")
        lines.append("ALTERNATIVAS A CONSIDERAR:")
        for alt in r["alternatives"]:
            lines.append(f"  - {alt}")
    return "\n".join(_prefix(lines))


@_tool()
async def bfa_recommend_product(goal: str, amount_kz: float, horizon_months: int,
                                risk_tolerance: str = "medio") -> str:
    """Recomenda produto por objectivo: 'poupar','investir','financiar'. Risk: baixo/medio/alto."""
    r = prod.recommend_product(goal, amount_kz, horizon_months, risk_tolerance)
    lines = [
        "Recomendação BFA",
        f"- Objectivo: {r['goal']}",
        f"- Montante: {r['amount']:,.2f} Kz",
        f"- Horizonte: {r['horizon_months']} meses",
        f"- Tolerância ao risco: {r['risk_tolerance']}",
        "",
        "PRODUTOS SUGERIDOS:",
    ]
    for rec in r["recommendations"]:
        lines.append(f"  - [{rec['code']}] {rec['reason']}")
    lines.append("")
    lines.append(r["note"])
    return "\n".join(_prefix(lines))


@_tool()
async def bfa_compare_products(product_code_a: str, product_code_b: str) -> str:
    """Compara dois produtos BFA lado-a-lado (taxas, montantes, prazos, divisa)."""
    r = prod.compare_products(product_code_a, product_code_b)
    a, b = r["product_a"], r["product_b"]
    qd = r["quick_diff"]
    lines = [
        f"Comparação: {a['data'].get('name')} vs {b['data'].get('name')}",
        "",
        f"{'Métrica':<25} | {'A':<25} | {'B':<25}",
        "-" * 80,
        f"{'Taxa (% ano)':<25} | {str(qd['rate_a']):<25} | {str(qd['rate_b']):<25}",
        f"{'Montante mínimo':<25} | {str(qd['min_amount_a']):<25} | {str(qd['min_amount_b']):<25}",
        f"{'Divisa':<25} | {str(qd['currency_a']):<25} | {str(qd['currency_b']):<25}",
    ]
    return "\n".join(_prefix(lines))


# =====================================================================
# CONTEXTO MACRO
# =====================================================================

@_tool()
async def bfa_macro_context() -> str:
    """Taxa BNA actual + inflação (indicativos) para contextualizar decisões."""
    lines = [
        "Contexto macro Angola (indicativo):",
        f"- Taxa básica BNA: {prod.TAXA_BNA_PCT}%",
        f"- Inflação anual: {prod.INFLACAO_ANUAL_PCT}%",
        "",
        "Nota: DP ou poupança abaixo da inflação implicam perda de poder de compra em termos reais.",
        f"      Com inflação de {prod.INFLACAO_ANUAL_PCT}%, só produtos a >= {prod.INFLACAO_ANUAL_PCT}% protegem contra isso.",
    ]
    return "\n".join(_prefix(lines))


if __name__ == "__main__":
    mcp.run()
