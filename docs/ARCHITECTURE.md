# Architecture — bfa-mcp

## Overview

`bfa-mcp` is a Model Context Protocol (MCP) server that makes banking information and simulations from BFA (Banco de Fomento Angola) available to AI assistants (Claude Desktop, Cursor, ChatGPT) in natural language.

The current implementation is a **scaffold in simulation-only mode**. Nothing touches real BFA systems. The architecture is designed so that the day BFA grants API access, only a single module (`bfa_client.py`) needs an `official` branch — all MCP tool contracts remain stable.

## High-level diagram

```mermaid
flowchart TB
    subgraph AI["AI Clients"]
        C1[Claude Desktop]
        C2[Cursor]
        C3[ChatGPT]
    end

    subgraph MCP["MCP Layer (server.py)"]
        T[34 tools<br/>accounts · transfers · cards ·<br/>FX · fees · savings · DP · credit · bonds]
    end

    subgraph VAL["Validation (validation.py)"]
        P[Pydantic schemas]
    end

    subgraph BIZ["Business Logic"]
        PR[products.py<br/>simulators + explainers]
        CL[bfa_client.py<br/>mock / official]
    end

    subgraph SEC["Security Layer"]
        G[OFFICIAL mode gate]
        M[IBAN masking]
        S[secrets CSPRNG]
    end

    subgraph DATA["Persistence"]
        DB[(SQLite WAL<br/>~/.bfa-mcp/state.db)]
        AL[Audit log<br/>500 entry retention]
    end

    subgraph EXT["External (future)"]
        BFA[BFA Official API<br/>OAuth 2.0 + PKCE]
    end

    C1 & C2 & C3 -->|JSON-RPC| T
    T --> P
    P --> PR
    P --> CL
    T --> SEC
    CL -.pending authorization.-> BFA
    CL --> DB
    PR --> DB
    SEC --> AL
    DB --- AL
```

## Modules

### `server.py` — MCP tool surface (34 tools)

The entry point. Uses `FastMCP` from the `mcp` SDK. Each tool is a thin async function decorated with `@mcp.tool()` that:

1. Receives user inputs (strings, numbers, optional flags)
2. Delegates to `bfa_client` (data access) or `products` (simulation)
3. Formats a human-readable string response

Tools are grouped in 10 categories (accounts, transfers, cards, Multicaixa, FX, fees, branches, business, savings, DP, credit, bonds, explainer). See [API.md](API.md).

### `validation.py` — Input schemas

All tool inputs that matter (amounts, IBANs, operators, product codes) pass through Pydantic schemas before any business logic. Fail-fast.

Key schemas:
- `TransferInput`, `CardlessWithdrawInput`, `MobileRechargeInput`, `SalaryBatchInput`
- `LoanSimulationInput`, `SavingsGrowthInput`, `TermDepositInput`, `BondInvestmentInput`
- `EligibilityInput`, `RecommendInput`
- Helpers: `is_valid_iban_ao()`, `mask_iban()`, `mask_phone()`

### `bfa_client.py` — Data access abstraction

Two modes, selected via `BFA_MODE` env var:

- **`mock` (default)**: Returns demo data with unambiguously fake identifiers (IBANs with bank code `9999` which doesn't exist; cards ending `0000`; all labels prefixed with `[DEMO]`).
- **`official`**: Reserved for the day BFA authorizes integration. Will use OAuth 2.0 + PKCE against a BFA-provided sandbox. **Currently refuses to start** unless `BFA_OFFICIAL_AUTHORIZED=true` + `BFA_CLIENT_ID` + `BFA_CLIENT_SECRET` are all set (see "Security gates" below).

### `products.py` — Simulators + catalogue

Deterministic financial math, no I/O. Contains:
- Product catalogues (5 savings, 5 term deposits, 5 credit, 5 securities)
- `simulate_loan()` — French amortization system
- `simulate_term_deposit()` — simple interest with IAC tax + early withdrawal penalty
- `simulate_savings_growth()` — compound interest with monthly contributions
- `simulate_bond_investment()` — zero-coupon or semestral coupon models
- `credit_eligibility()` — 35% effort rate rule
- `amortization_schedule()`, `explain_product()`, `recommend_product()`, `compare_products()`

Each simulator validates its own inputs beyond what Pydantic captures (product-specific min/max, horizon compatibility).

### `storage.py` — SQLite persistence

Replaces an earlier JSON-file implementation. Key design decisions:

- **SQLite with WAL journaling** — safe concurrent reads during writes
- **Foreign keys ON**, CHECK constraints on amounts (defense in depth)
- **File permissions 600** (user-only), directory 700 — best-effort on Windows
- **Audit log** — every write operation logged with masked IBANs, 500 entry retention
- **CSPRNG codes** — `secrets.choice()` not `random` for cardless withdrawal
- Stored at `~/.bfa-mcp/state.db`

Four tables: `simulated_transfers`, `cardless_withdrawals`, `mobile_recharges`, `salary_batches`, plus `audit_log`.

## Security gates

### Mode selection

```
BFA_MODE=mock                       → always works
BFA_MODE=official (no auth)         → RuntimeError at import
BFA_MODE=official (auth + no creds) → RuntimeError at import
BFA_MODE=official (auth + creds)    → loads (NotImplementedError when called,
                                      until real adapter is written)
BFA_MODE=anything_else              → RuntimeError at import
```

### Data minimization

- IBAN masking in audit log (`AO06999***001`)
- Phone masking helper available
- No real customer data in repo (all `[DEMO]` prefixed)
- Mock IBANs use bank code `9999` which doesn't exist in Angola

### Operation safety

- **Every** write operation (transfer, withdrawal, recharge, salary batch) sets `status="SIMULATED_ONLY"` in DB
- Every response carries a note explaining nothing real happened
- Every change goes through the Pydantic schema first; invalid inputs raise `ValidationError`

## Testing

```
tests/
├── test_validation.py     # 25 cases — schemas + IBAN helpers
├── test_products.py       # 30 cases — simulators + financial sanity
├── test_storage.py        # 11 cases — SQLite roundtrip + audit masking
└── test_official_gate.py  # 5 cases  — mode gate behaviour
```

Each test runs in an isolated temp `HOME` directory (see `conftest.py`) so no test pollutes another's database.

CI runs on Python 3.10, 3.11, 3.12 via GitHub Actions.

## Roadmap for official integration

When BFA authorizes integration:

1. Fill `bfa_client.py` official branch with real HTTP calls
2. Replace `simulate_transfer` DB writes with authenticated POST to BFA API, keeping audit log
3. Add OAuth 2.0 + PKCE device-code flow for end-user authentication
4. Implement idempotency keys on every write
5. Add HMAC-signed responses
6. Deploy as HTTPS endpoint (for ChatGPT integration)

None of the above is implemented today, by design.

## Decision log

- **SQLite over Postgres**: scaffold runs locally, single user. Postgres becomes relevant only for multi-user production.
- **Pydantic v2**: enforced at version `>=2.5,<3.0` for stable `field_validator` API.
- **`mcp<2.0.0`**: locked because v2 renamed `FastMCP` to `MCPServer`.
- **Mock IBAN scheme `AO06.9999.XXXX...`**: bank code `9999` is deliberately invalid in Angola — no real system accepts it.
- **No dependency on BNA API**: inflation / Taxa BNA values are hard-coded as "indicative" in `products.py`. If BFA provides a feed, this becomes dynamic.
