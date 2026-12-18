"""Cliente BFA (abstracção de API).

Modos suportados:
- MOCK (predefinição): devolve dados de exemplo baseados em informação
  pública do BFA (preçário v71, BFA Net, BFA App 2.0). Para desenvolvimento
  e demo sem tocar em sistemas reais.
- OFFICIAL: ligaria à API oficial do BFA quando houver autorização escrita
  e credenciais OAuth 2.0. Angola ainda não tem Open Banking regulado;
  este caminho fica preparado para quando existir.

Definir com `BFA_MODE=official` + `BFA_CLIENT_ID` + `BFA_CLIENT_SECRET`.
"""
from __future__ import annotations

import os
from typing import Any

CLIENT_MODE = os.getenv("BFA_MODE", "mock").lower()
CLIENT_ID = os.getenv("BFA_CLIENT_ID", "").strip()
CLIENT_SECRET = os.getenv("BFA_CLIENT_SECRET", "").strip()
BASE_URL = os.getenv("BFA_API_BASE", "https://api.bfa.ao")  # hipotético

# Gate de segurança: o modo OFFICIAL só arranca com autorização explícita
# E credenciais presentes. Angola ainda não tem Open Banking regulado, e este
# scaffold não deve nunca tentar operações reais sem autorização BFA formal.
_OFFICIAL_AUTHORIZED = os.getenv("BFA_OFFICIAL_AUTHORIZED", "").lower() == "true"

if CLIENT_MODE == "official":
    if not _OFFICIAL_AUTHORIZED:
        raise RuntimeError(
            "BFA_MODE=official requer BFA_OFFICIAL_AUTHORIZED=true no ambiente, "
            "atestando que existe autorização escrita do BFA para integração. "
            "Enquanto não houver essa autorização, use BFA_MODE=mock. "
            "Contactar bfa@bfa.ao / +244 923 120 120 para iniciar o processo."
        )
    if not CLIENT_ID or not CLIENT_SECRET:
        raise RuntimeError(
            "BFA_MODE=official requer BFA_CLIENT_ID e BFA_CLIENT_SECRET "
            "fornecidos pelo BFA (OAuth 2.0). Nunca expor estas credenciais em texto; "
            "usar gestor de segredos (AWS Secrets Manager, HashiCorp Vault, etc)."
        )
elif CLIENT_MODE not in ("mock",):
    raise RuntimeError(f"BFA_MODE inválido: {CLIENT_MODE!r}. Valores: 'mock' ou 'official'.")


# ---------------------------------------------------------------------------
# MOCK DATA (baseado em informação pública do BFA)
# ---------------------------------------------------------------------------

# NOTA: IBANs mock usam código banco 9999 (inexistente). NUNCA serão aceites por qualquer banco real.
# IBANs mock usam código banco 9999 (não existe). Nunca serão aceites por qualquer banco real.
_MOCK_ACCOUNTS = [
    {"iban": "AO06.9999.0000.0000.0000.0001.0", "type": "[DEMO] Conta Ordem Particulares", "currency": "AOA", "balance": 1_245_780.50, "available": 1_245_780.50, "status": "active"},
    {"iban": "AO06.9999.0000.0000.0000.0002.0", "type": "[DEMO] Conta Ordem USD",           "currency": "USD", "balance": 2_450.00,    "available": 2_450.00,    "status": "active"},
    {"iban": "AO06.9999.0000.0000.0000.0003.0", "type": "[DEMO] Subconta Poupança",         "currency": "AOA", "balance": 850_000.00,  "available": 850_000.00,  "status": "active"},
]

_MOCK_BUSINESS_ACCOUNTS = [
    {"iban": "AO06.9999.0000.0000.0000.9001.0", "type": "[DEMO] Conta Ordem Empresas",     "currency": "AOA", "balance": 42_380_500.00, "available": 42_380_500.00, "status": "active"},
    {"iban": "AO06.9999.0000.0000.0000.9002.0", "type": "[DEMO] Conta Ordem Empresas USD", "currency": "USD", "balance": 125_000.00,    "available": 125_000.00,    "status": "active"},
]

# Todas as descrições começam com [DEMO] para ser visualmente claro
_MOCK_TRANSACTIONS = [
    {"date": "2026-11-27", "desc": "[DEMO] TRF KWiK de FUNC_DEMO_A",   "amount":   85_000.00, "currency": "AOA", "balance_after": 1_245_780.50},
    {"date": "2026-11-26", "desc": "[DEMO] LEV MC Bluecard DEMO",      "amount":  -40_000.00, "currency": "AOA", "balance_after": 1_160_780.50},
    {"date": "2026-11-25", "desc": "[DEMO] PAG SRV Telecom DEMO",      "amount":   -5_000.00, "currency": "AOA", "balance_after": 1_200_780.50},
    {"date": "2026-11-24", "desc": "[DEMO] TRF INT Ordenado FIC",      "amount":  450_000.00, "currency": "AOA", "balance_after": 1_205_780.50},
    {"date": "2026-11-22", "desc": "[DEMO] COMPRA POS Loja Fictícia",  "amount":  -32_450.00, "currency": "AOA", "balance_after":   755_780.50},
    {"date": "2026-11-20", "desc": "[DEMO] TRF EXT p/ FUNC_DEMO_B",    "amount":  -150_000.00, "currency": "AOA", "balance_after":   788_230.50},
    {"date": "2026-11-19", "desc": "[DEMO] COMIS TRF EXT",             "amount":    -1_500.00, "currency": "AOA", "balance_after":   938_230.50},
]

# Últimos 4 dígitos "0000" = cartão de demonstração, obviamente não existe
_MOCK_CARDS = [
    {"id": "c_demo_001", "type": "[DEMO] Multicaixa Bluecard", "number_masked": "**** **** **** 0000", "limit_daily": 300_000, "limit_monthly": 3_000_000, "status": "active", "expiry": "12/2099"},
    {"id": "c_demo_002", "type": "[DEMO] VISA Classic",         "number_masked": "**** **** **** 0001", "limit_daily": 500_000, "limit_monthly": 5_000_000, "status": "active", "expiry": "12/2099"},
    {"id": "c_demo_003", "type": "[DEMO] VISA Gold",            "number_masked": "**** **** **** 0002", "limit_daily": 2_000_000, "limit_monthly": 15_000_000, "status": "blocked", "expiry": "12/2099"},
]

# Câmbios e comissões carregados de config/tariff_v71.json (ver tariff.py).
from tariff import FEES as _MOCK_FEES, FX_RATES as _MOCK_FX  # noqa: E402

# 194 balcões nacionais - amostra representativa
_MOCK_BRANCHES = [
    {"id": "b_001", "name": "BFA Agência Central Luanda",  "address": "Rua Amílcar Cabral, Luanda",    "city": "Luanda",   "region": "Luanda",   "hours": "08:00-15:00", "has_atm": True,  "has_private_banking": True,  "lat": -8.814, "lng": 13.233},
    {"id": "b_002", "name": "BFA Agência Talatona",         "address": "Via S8, Talatona",              "city": "Luanda",   "region": "Luanda",   "hours": "08:30-15:00", "has_atm": True,  "has_private_banking": False, "lat": -8.916, "lng": 13.204},
    {"id": "b_003", "name": "BFA Centro Empresas Luanda",   "address": "Rua Marechal Brós Tito, Luanda", "city": "Luanda",   "region": "Luanda",   "hours": "09:00-15:00", "has_atm": True,  "has_private_banking": False, "lat": -8.822, "lng": 13.232},
    {"id": "b_004", "name": "BFA Agência Benguela",         "address": "Rua Sacadura Cabral, Benguela", "city": "Benguela", "region": "Benguela", "hours": "08:30-15:00", "has_atm": True,  "has_private_banking": False, "lat": -12.577, "lng": 13.407},
    {"id": "b_005", "name": "BFA Agência Lobito",           "address": "Rua Comandante Dangereux",      "city": "Lobito",   "region": "Benguela", "hours": "08:30-15:00", "has_atm": True,  "has_private_banking": False, "lat": -12.348, "lng": 13.546},
    {"id": "b_006", "name": "BFA Agência Huambo",           "address": "Rua da República, Huambo",      "city": "Huambo",   "region": "Huambo",   "hours": "08:30-15:00", "has_atm": True,  "has_private_banking": False, "lat": -12.776, "lng": 15.739},
    {"id": "b_007", "name": "BFA Agência Lubango",          "address": "Av. 1º de Maio, Lubango",        "city": "Lubango",  "region": "Huíla",    "hours": "08:30-15:00", "has_atm": True,  "has_private_banking": False, "lat": -14.918, "lng": 13.491},
    {"id": "b_008", "name": "BFA Agência Namibe",           "address": "Rua Comandante Cowboy",         "city": "Moçâmedes", "region": "Namibe",  "hours": "08:30-15:00", "has_atm": False, "has_private_banking": False, "lat": -15.195, "lng": 12.151},
    {"id": "b_009", "name": "BFA Private Banking Luanda",   "address": "Avenida 4 de Fevereiro",        "city": "Luanda",   "region": "Luanda",   "hours": "09:00-16:00", "has_atm": False, "has_private_banking": True,  "lat": -8.810, "lng": 13.237},
]

_MOCK_MOBILE_OPERATORS = ["Unitel", "Africell", "Movicel"]

_MOCK_PAYMENT_SERVICES = [
    {"code": "99001", "name": "EDEL - Água Luanda"},
    {"code": "99002", "name": "ENDE - Electricidade"},
    {"code": "99101", "name": "Unitel - Carregamento"},
    {"code": "99102", "name": "Africell - Carregamento"},
    {"code": "99201", "name": "TV Cabo"},
    {"code": "99301", "name": "AGT - Impostos"},
    {"code": "99401", "name": "INSS - Segurança Social"},
]


def _haversine_km(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    import math
    R = 6371.0
    dlat = math.radians(lat2 - lat1)
    dlng = math.radians(lng2 - lng1)
    a = (math.sin(dlat / 2) ** 2 +
         math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) *
         math.sin(dlng / 2) ** 2)
    return 2 * R * math.asin(math.sqrt(a))


# ---------------------------------------------------------------------------
# API surface used by server.py
# ---------------------------------------------------------------------------

async def list_accounts(scope: str = "particulares") -> list[dict[str, Any]]:
    if CLIENT_MODE == "mock":
        return list(_MOCK_BUSINESS_ACCOUNTS if scope == "empresas" else _MOCK_ACCOUNTS)
    raise NotImplementedError("BFA_MODE=official requer autorização oficial BFA.")


async def account_balance(iban: str) -> dict[str, Any] | None:
    if CLIENT_MODE == "mock":
        for a in _MOCK_ACCOUNTS + _MOCK_BUSINESS_ACCOUNTS:
            if a["iban"] == iban:
                return a
        return None
    raise NotImplementedError("BFA_MODE=official requer autorização oficial BFA.")


async def account_statement(iban: str, days: int = 30, limit: int = 50) -> list[dict[str, Any]]:
    if CLIENT_MODE == "mock":
        return list(_MOCK_TRANSACTIONS[:limit])
    raise NotImplementedError("BFA_MODE=official requer autorização oficial BFA.")


async def list_cards() -> list[dict[str, Any]]:
    if CLIENT_MODE == "mock":
        return list(_MOCK_CARDS)
    raise NotImplementedError("BFA_MODE=official requer autorização oficial BFA.")


async def card_details(card_id: str) -> dict[str, Any] | None:
    if CLIENT_MODE == "mock":
        return next((c for c in _MOCK_CARDS if c["id"] == card_id), None)
    raise NotImplementedError("BFA_MODE=official requer autorização oficial BFA.")


async def fx_rates(pair: str | None = None) -> dict[str, Any]:
    if CLIENT_MODE == "mock":
        if pair and pair.upper() in _MOCK_FX:
            return {pair.upper(): _MOCK_FX[pair.upper()]}
        return dict(_MOCK_FX)
    raise NotImplementedError("BFA_MODE=official requer autorização oficial BFA.")


async def fx_simulate(from_currency: str, to_currency: str, amount: float) -> dict[str, Any]:
    """Simula conversão cambial usando a lógica correcta do balcão:

    - Cliente **vende** divisa estrangeira ao banco → usa a cotação de COMPRA
      (buy). Ex: USD→AOA entrega USD e recebe Kz ao rate buy.
    - Cliente **compra** divisa estrangeira ao banco → usa a cotação de VENDA
      (sell). Ex: AOA→USD entrega Kz e recebe USD ao rate sell.

    Inclui estimativa de imposto de selo sobre operações cambiais (Verba 22 da
    Tabela do IS — valor em `macro.fx_stamp_duty_pct` do preçário).
    """
    if CLIENT_MODE != "mock":
        raise NotImplementedError("BFA_MODE=official requer autorização oficial BFA.")
    from_cur = from_currency.upper()
    to_cur = to_currency.upper()
    if from_cur == to_cur:
        raise ValueError("Divisas de origem e destino não podem ser iguais.")
    if amount <= 0:
        raise ValueError("Montante tem de ser > 0.")

    # Par directo: FROM → TO. Se FROM é a divisa estrangeira e TO é AOA,
    # o cliente está a VENDER divisa ao banco → banco paga à cotação BUY.
    direct = f"{from_cur}_{to_cur}"
    inverse = f"{to_cur}_{from_cur}"
    from tariff import FX_STAMP_DUTY_PCT  # import local evita ciclo
    if direct in _MOCK_FX:
        # Cliente vende FROM (divisa) e recebe TO (AOA). Banco compra: usa BUY.
        rate = _MOCK_FX[direct]["buy"]
        amount_to = amount * rate
        pair_shown = direct
    elif inverse in _MOCK_FX:
        # Cliente compra TO (divisa) com FROM (AOA). Banco vende: usa SELL.
        rate_sell = _MOCK_FX[inverse]["sell"]
        amount_to = amount / rate_sell
        rate = 1 / rate_sell
        pair_shown = inverse
    else:
        raise ValueError(f"Par cambial {direct} não disponível no BFA.")

    # Imposto de selo cambial em AOA. Determina o montante em AOA da operação
    # para aplicar a % (lado AOA da operação).
    aoa_amount = amount if from_cur == "AOA" else amount_to if to_cur == "AOA" else 0
    stamp_duty_kz = round(aoa_amount * FX_STAMP_DUTY_PCT / 100, 2)
    return {
        "pair": pair_shown,
        "rate": rate,
        "amount_from": amount,
        "amount_to": round(amount_to, 2),
        "stamp_duty_kz": stamp_duty_kz,
        "fee_kz": 0,
    }


async def list_fees(category: str | None = None) -> dict[str, Any]:
    if CLIENT_MODE == "mock":
        if category:
            return {k: v for k, v in _MOCK_FEES.items() if category.lower() in k}
        return dict(_MOCK_FEES)
    raise NotImplementedError("BFA_MODE=official requer autorização oficial BFA.")


async def list_payment_services() -> list[dict[str, Any]]:
    if CLIENT_MODE == "mock":
        return list(_MOCK_PAYMENT_SERVICES)
    raise NotImplementedError("BFA_MODE=official requer autorização oficial BFA.")


async def list_branches(
    latitude: float | None = None,
    longitude: float | None = None,
    region: str | None = None,
    has_private_banking: bool = False,
    limit: int = 10,
) -> list[dict[str, Any]]:
    if CLIENT_MODE == "mock":
        results = list(_MOCK_BRANCHES)
        if region:
            results = [b for b in results if region.lower() in b["region"].lower()]
        if has_private_banking:
            results = [b for b in results if b.get("has_private_banking")]
        if latitude is not None and longitude is not None:
            results.sort(key=lambda b: _haversine_km(latitude, longitude, b["lat"], b["lng"]))
        return results[:limit]
    raise NotImplementedError("BFA_MODE=official requer autorização oficial BFA.")


async def mobile_operators() -> list[str]:
    if CLIENT_MODE == "mock":
        return list(_MOCK_MOBILE_OPERATORS)
    raise NotImplementedError("BFA_MODE=official requer autorização oficial BFA.")
