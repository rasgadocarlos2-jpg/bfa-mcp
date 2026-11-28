# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [1.2.0] — 2026-11-28

### Added
- `docs/ARCHITECTURE.md` with Mermaid diagram
- `SECURITY.md` with threat model and reporting policy
- `CONTRIBUTING.md` with dev setup + workflow
- `CHANGELOG.md` (this file)
- `docs/ROADMAP.md` with 6 milestones (M0–M6)
- `docs/API.md` with full tool contract reference
- `docs/DATA_SOURCES.md` with provenance of all data
- `docs/DEPLOYMENT.md` with local / Docker / future HTTPS endpoint guidance
- `.env.example` template
- `Dockerfile` for containerized deploys
- `.pre-commit-config.yaml` with ruff + pytest hooks
- GitHub issue templates (bug, feature, security) and PR template
- `docs/decisions/` folder for Architecture Decision Records (ADRs)

### Changed
- All mock IBANs now use bank code `9999` (invalid in Angola) with `[DEMO]` labels
- All mock transactions prefixed `[DEMO]`, all mock cards end in `0000`
- Mock card expiry dates changed to `12/2099` for clarity

### Security
- Mock data is now unambiguously fake and cannot be mistaken for real banking data

## [1.1.0] — 2026-11-27

### Added
- `validation.py` with Pydantic schemas for all tool inputs
- SQLite persistence with WAL, Foreign Keys, CHECK constraints
- File permission 600 / 700 best-effort on Windows
- Audit log masks IBANs before writing (500-entry retention)
- OFFICIAL mode safety gate: requires `BFA_OFFICIAL_AUTHORIZED=true` + credentials
- `secrets.choice()` CSPRNG for cardless withdrawal codes
- 84 pytest tests across `validation`, `products`, `storage`, `official_gate`
- GitHub Actions CI matrix across Python 3.10, 3.11, 3.12
- `ruff` linting configured in `pyproject.toml`

### Fixed
- `simulate_loan` zero-rate edge case
- `simulate_term_deposit` early-withdrawal bounds validation
- `simulate_savings_growth` min-amount via initial OR annualized contribution
- `simulate_bond_investment` clearer model field and IAC note by product type
- `recommend_product` now filters products incompatible with horizon
- `credit_eligibility` validates all inputs + enforces product amount range
- `amortization_schedule` floors balance at 0, handles zero rate

### Changed
- README tool count corrected (36 → 34, verified by grep)
- README expanded "Segurança por design" section
- Dependencies pinned: `pydantic>=2.5,<3.0`

## [1.0.0] — 2026-11-27

### Added
- Public release of `bfa-mcp` scaffold
- 34 MCP tools across accounts, transfers, cards, Multicaixa, FX, fees, branches, business
- 15 simulators/explainers added as `products.py`: savings, DP, credit, bonds + recommend/compare/explain
- JSON-based storage (superseded in 1.1)
- Public info sources documented in README
