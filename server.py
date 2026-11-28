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
from typing import Optional

from mcp.server.fastmcp import FastMCP

from bfa_client import (
    list_accounts, account_balance, account_statement,
    list_cards, card_details,
    fx_rates, fx_simulate,
    list_fees, list_payment_services,
    list_branches, mobile_operators,
    CLIENT_MODE,
)
import storage

mcp = FastMCP("bfa")

DEFAULT_LAT = float(os.getenv("BFA_DEFAULT_LAT", "-8.814"))
DEFAULT_LNG = float(os.getenv("BFA_DEFAULT_LNG", "13.233"))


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

@mcp.tool()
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


@mcp.tool()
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


@mcp.tool()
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

@mcp.tool()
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


@mcp.tool()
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


@mcp.tool()
async def bfa_transfer_kwik(from_iban: str, to_phone_or_iban: str, amount: float) -> str:
    """SIMULA transferência instantânea KWiK (telefone ou IBAN). Não executa."""
    sim = storage.simulate_transfer(from_iban, to_phone_or_iban, amount, "AOA", "kwik", "KWiK")
    lines = [
        f"[SIMULAÇÃO] KWiK {sim['id']}",
        f"- De: {from_iban}",
        f"- Para: {to_phone_or_iban}",
        f"- Montante: {_fmt_kz(amount)}",
        f"- Comissão: {_fmt_kz(sim['fee_kz'])}",
        f"- ETA: instantânea",
        f"- AVISO: {sim['note']}",
    ]
    return "\n".join(_prefix(lines))


@mcp.tool()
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
        f"- Nota: parceria Citibank (único banco angolano com correspondência directa) pode reduzir intermediários.",
        f"- AVISO: {sim['note']}",
    ]
    return "\n".join(_prefix(lines))


@mcp.tool()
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

@mcp.tool()
async def bfa_list_cards() -> str:
    """Lista cartões (Multicaixa Bluecard, VISA Classic/Gold) com limites e estado."""
    cards = await list_cards()
    lines = [f"Cartões BFA ({len(cards)}):"]
    for c in cards:
        lines.append(f"- [{c['id']}] {c['type']} {c['number_masked']} | diário {_fmt_kz(c['limit_daily'])} | mensal {_fmt_kz(c['limit_monthly'])} | {c['status']} | val {c['expiry']}")
    return "\n".join(_prefix(lines))


@mcp.tool()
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

@mcp.tool()
async def bfa_cardless_withdrawal(amount_kz: float, from_iban: str) -> str:
    """SIMULA geração de código Multicaixa para levantamento sem cartão (função da BFA App)."""
    item = storage.generate_cardless_withdrawal(amount_kz, from_iban)
    lines = [
        f"[SIMULAÇÃO] Levantamento sem cartão {item['id']}",
        f"- Código: {item['code']} (expira em {item['expires_in_min']} min)",
        f"- Montante: {_fmt_kz(amount_kz)}",
        f"- Conta de débito: {from_iban}",
        f"- Como usar (regra Multicaixa): num ATM, Serviços > Levantamento sem cartão > inserir código.",
        f"- AVISO: {item['note']}",
    ]
    return "\n".join(_prefix(lines))


@mcp.tool()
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


@mcp.tool()
async def bfa_list_payment_services() -> str:
    """Códigos de serviços pagáveis via referência Multicaixa (EDEL, ENDE, Unitel, AGT, etc)."""
    svcs = await list_payment_services()
    lines = [f"Serviços pagáveis ({len(svcs)}):"]
    for s in svcs:
        lines.append(f"- [{s['code']}] {s['name']}")
    return "\n".join(_prefix(lines))


@mcp.tool()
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

@mcp.tool()
async def bfa_fx_rates(pair: Optional[str] = None) -> str:
    """Cotações BFA de divisas (USD/AOA, EUR/AOA, ZAR/AOA, GBP/AOA). pair opcional ex. 'USD_AOA'."""
    rates = await fx_rates(pair)
    lines = ["Cotações BFA (indicativas):"]
    for p, r in rates.items():
        lines.append(f"- {p}: compra {r['buy']:.2f} | venda {r['sell']:.2f} | média {r['mid']:.2f}")
    return "\n".join(_prefix(lines))


@mcp.tool()
async def bfa_fx_simulate(from_currency: str, to_currency: str, amount: float) -> str:
    """Simula conversão cambial. Ex: AOA -> USD de 500.000 Kz."""
    r = await fx_simulate(from_currency, to_currency, amount)
    lines = [
        f"Conversão {from_currency.upper()} -> {to_currency.upper()}",
        f"- Montante origem: {amount:.2f} {from_currency.upper()}",
        f"- Taxa aplicada: {r['rate']:.4f}",
        f"- Montante destino: {r['amount_to']:.2f} {to_currency.upper()}",
        f"- Comissão: {_fmt_kz(r['fee_kz'])}",
    ]
    return "\n".join(_prefix(lines))


# =====================================================================
# PREÇÁRIO / COMISSÕES
# =====================================================================

@mcp.tool()
async def bfa_list_fees(category: Optional[str] = None) -> str:
    """Comissões do preçário BFA (v71, em vigor desde 29-05-2026). Filtra por palavra-chave: 'transfer','card','withdraw','account','statement'."""
    fees = await list_fees(category)
    if not fees:
        return "Sem comissões encontradas com esse filtro."
    lines = [f"Preçário BFA v71 ({len(fees)} itens):"]
    for k, v in fees.items():
        lines.append(f"- {v['desc']}: {_fmt_kz(v['fee_kz'])}")
    return "\n".join(_prefix(lines))


# =====================================================================
# REDE / BALCÕES
# =====================================================================

@mcp.tool()
async def bfa_list_branches(
    latitude: float = DEFAULT_LAT,
    longitude: float = DEFAULT_LNG,
    region: Optional[str] = None,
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
        if b.get("has_atm"): tags.append("ATM")
        if b.get("has_private_banking"): tags.append("Private")
        tag = f" [{', '.join(tags)}]" if tags else ""
        lines.append(f"- {b['name']} ({b['city']}) {b['hours']}{tag} - {b['address']}")
    return "\n".join(_prefix(lines))


# =====================================================================
# EMPRESAS — LOTE SALÁRIOS
# =====================================================================

@mcp.tool()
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


@mcp.tool()
async def bfa_list_salary_batches(limit: int = 10) -> str:
    """Lista lotes de salários simulados (empresas)."""
    batches = storage.list_salary_batches(limit)
    if not batches:
        return "Sem lotes preparados."
    lines = [f"Lotes de salários ({len(batches)}):"]
    for b in batches:
        lines.append(f"- [{b['id']}] {b['count']} func. | {_fmt_kz(b['total_kz'])} | {b['from_iban']}")
    return "\n".join(_prefix(lines))


if __name__ == "__main__":
    mcp.run()
