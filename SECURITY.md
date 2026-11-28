# Security Policy

## Scope

`bfa-mcp` is a **simulation-only scaffold**. It does not execute real banking operations. The threat model therefore focuses on:

1. Preventing accidental connection to real BFA systems without authorization.
2. Preventing data leakage via logs / state files.
3. Preventing input abuse (injection, overflow, crash).
4. Preserving an auditable trail of every simulated operation.

## Supported versions

| Version | Supported |
|---|---|
| `>= 1.1.0` | ✅ |
| `< 1.1.0` | ❌ Please upgrade |

## Reporting a vulnerability

Please **do not open a public GitHub issue** for security findings.

Email **rasgadocarlos2@gmail.com** with:
- Description of the issue
- Steps to reproduce
- Impact assessment (what could an attacker do?)
- Suggested fix if any

I aim to acknowledge within **72 hours** and publish a patch within **14 days** depending on severity.

For vulnerabilities affecting the hypothetical OFFICIAL mode (not yet implemented), note that this mode refuses to start by default — any bypass of that gate is critical.

## Security model

### 1. No real operations

Every function that writes state sets `status="SIMULATED_ONLY"` and a note stating the operation was not executed. The OFFICIAL mode is gated at module import time.

### 2. Data minimization

- IBANs masked in audit log (`AO06999***001`)
- No real customer data in the repository
- Mock IBANs use bank code `9999` (invalid in Angola)
- Cards end in `0000`, all identifiers prefixed `[DEMO]`

### 3. Input validation

All public tool inputs pass through Pydantic schemas (`validation.py`) before business logic. Invalid inputs raise `ValidationError`, never silent failure.

### 4. Secure code generation

Cardless withdrawal codes use `secrets.choice()` (CSPRNG), not `random`.

### 5. Persistence hardening

- SQLite with WAL journaling + Foreign Keys
- CHECK constraints at the schema level
- File permissions `600` (user-only), directory `700` — best-effort on Windows
- Audit log with 500-entry retention

### 6. OFFICIAL mode gate

`BFA_MODE=official` refuses to start unless **all** of these are true:
- `BFA_OFFICIAL_AUTHORIZED=true` (explicit flag attesting written BFA authorization exists)
- `BFA_CLIENT_ID` is set (OAuth client id from BFA)
- `BFA_CLIENT_SECRET` is set (OAuth secret from BFA)

Any invalid `BFA_MODE` value also raises `RuntimeError` at import.

### 7. Sensitive config

Never commit `.env` files. Use `.env.example` as template. Secrets in production environments should come from a dedicated secret store (AWS Secrets Manager, HashiCorp Vault, Azure Key Vault), never from plain environment variables in persistent storage.

## Not in scope (yet)

These will be added **only** when BFA authorizes official integration:

- OAuth 2.0 + PKCE device-code flow
- Signed HMAC responses
- Idempotency keys for write operations
- Rate limiting per tool
- Multi-factor confirmation for transfers above a threshold
- Scope separation (read vs write)
- TLS certificate pinning

## Known limitations

- File permission enforcement (600/700) is best-effort on Windows. On Windows, use NTFS ACLs if deploying beyond a developer machine.
- SQLite is appropriate for a single-user developer scaffold. Multi-user production needs PostgreSQL.
- Mock data, while clearly fake, is still stored in cleartext locally. Do not commit the `state.db` file.
