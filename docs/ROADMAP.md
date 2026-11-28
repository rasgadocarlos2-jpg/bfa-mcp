# Roadmap

> Guidance, not a promise. Items under "Done" are shipped. Items beyond M3 depend on BFA formally authorizing integration.

## Status

| Milestone | Status |
|---|---|
| **M0** — Repository readiness | ✅ Done (v1.2) |
| **M1** — Core stabilization | ✅ Done (v1.1) |
| **M2** — Official public information | 🚧 In progress |
| **M3** — Remote MCP for ChatGPT | ⏸ Planned |
| **M4** — Authenticated private inquiries | 🔒 Blocked on BFA authorization |
| **M5** — Authorized banking operations | 🔒 Blocked on BFA authorization |
| **M6** — Production readiness | 🔒 Blocked on M4+M5 |

## Milestones

### M0 — Repository readiness ✅
- [x] License (MIT)
- [x] README with install + usage
- [x] Mock data unambiguously fake
- [x] `.env.example`, `Dockerfile`, `.pre-commit-config.yaml`
- [x] `docs/` folder with architecture, security, contributing, API, data sources, deployment
- [x] GitHub issue + PR templates
- [x] CHANGELOG

### M1 — Core stabilization ✅
- [x] Pydantic validation everywhere
- [x] SQLite persistence with WAL + CHECK constraints
- [x] CSPRNG for codes; IBAN masking in audit log
- [x] OFFICIAL mode safety gate
- [x] 84 pytest tests
- [x] GitHub Actions CI across Python 3.10/3.11/3.12
- [x] `ruff` linting

### M2 — Official public information 🚧
Grounded in verifiable BFA sources. The goal: when the MCP answers "what is the rate on a DP 365?", the answer should cite the source and date.

- [ ] Automated scraper for BFA preçário PDF (versioned)
- [ ] `knowledge/` module with product descriptions pulled from BFA brochures
- [ ] Each response includes citation (document + date)
- [ ] Mechanism to detect when preçário version changes
- [ ] Data provenance fully documented in `docs/DATA_SOURCES.md`

### M3 — Remote MCP for ChatGPT ⏸
Currently the server runs via stdio for Claude Desktop. For ChatGPT, it needs a remote endpoint.

- [ ] HTTPS endpoint (FastAPI wrapper around MCP server)
- [ ] MCP SSE transport
- [ ] Deploy on a public host (fly.io, railway, render)
- [ ] Rate limiting per IP
- [ ] Authentication (API key in demo; OAuth in production)
- [ ] Tested end-to-end in ChatGPT with a compatible plan

### M4 — Authenticated private inquiries 🔒
Requires BFA sandbox + authorization.

- [ ] OAuth 2.0 + PKCE device-code flow
- [ ] Per-user token storage (encrypted)
- [ ] Account inquiry tools against real sandbox
- [ ] Session isolation between users
- [ ] Consent screen (PSD2-style) per scope
- [ ] Tests against sandbox fixtures

### M5 — Authorized banking operations 🔒
Requires M4 + BFA approval for write operations.

- [ ] Idempotency keys for all writes
- [ ] Multi-factor confirmation for transfers above threshold
- [ ] HMAC-signed responses
- [ ] Per-tool scope authorization
- [ ] Limits per day / per week
- [ ] Regulatory compliance review (BNA)

### M6 — Production readiness 🔒
- [ ] Security review (external)
- [ ] Penetration test
- [ ] Load test
- [ ] Observability (structlog + Prometheus)
- [ ] Incident response runbook
- [ ] Formal BFA approval
- [ ] Controlled release

## Not in scope

- Non-BFA banks (BAI, BIC, etc). Those would be separate repos (`bai-direct-mcp`, etc).
- Non-Angolan banking regulations (PSD2, Open Banking UK).
- Investment advisory. The `recommend_product` tool is indicative; it does not constitute advice.
