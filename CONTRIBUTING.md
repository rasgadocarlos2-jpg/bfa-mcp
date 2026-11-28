# Contributing to bfa-mcp

Thank you for your interest. Contributions — code, docs, bug reports, security findings — are welcome.

## Before you start

- Read the [Architecture](docs/ARCHITECTURE.md) to understand the module layout.
- Read the [Security Policy](SECURITY.md). This project simulates banking operations; design decisions are conservative by default.
- Open an issue before a large PR so we can agree on scope.

## Ground rules

1. **Never commit real banking data.** Mock IBANs use bank code `9999`. Cards end in `0000`. All labels prefixed `[DEMO]`.
2. **Never remove the `SIMULATED_ONLY` safety net** on write operations.
3. **Never weaken the OFFICIAL mode gate** without written BFA authorization reflected in the repo.
4. **All inputs through Pydantic schemas** (`validation.py`) before business logic.
5. **New tools require tests.** See `tests/` for patterns.

## Dev setup

```bash
git clone https://github.com/rasgadocarlos2-jpg/bfa-mcp.git
cd bfa-mcp
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -e .
pip install pytest ruff
pytest tests/ -v
ruff check .
```

## Workflow

1. Fork the repository.
2. Create a feature branch: `git checkout -b feat/short-description` or `fix/short-description`.
3. Make focused commits (one logical change per commit).
4. Run the full test suite + ruff before pushing.
5. Open a Pull Request against `main`. Describe what and why. Reference the issue it closes.
6. CI must pass. One review required.

## Branch naming

- `feat/...` — new feature
- `fix/...` — bug fix
- `docs/...` — documentation only
- `refactor/...` — internal restructuring, no behavior change
- `test/...` — tests only
- `chore/...` — build / tooling

## Commit messages

Follow Conventional Commits where possible:

```
feat(storage): add idempotency key to transfers

Prevents duplicate execution when a client retries a transfer with
the same request id within the 24h window.

Closes #42
```

## Pull Request checklist

- [ ] Tests added / updated
- [ ] `pytest` passes locally (all green)
- [ ] `ruff check .` passes
- [ ] Documentation updated if public behavior changed
- [ ] `CHANGELOG.md` entry under `[Unreleased]`
- [ ] No real banking data introduced

## Code of conduct

Be respectful. Assume good intent. Explain reasoning when giving feedback. Disagreement is fine; dismissiveness is not.

## Security findings

Do **not** open public issues for vulnerabilities. See [SECURITY.md](SECURITY.md).

## Questions

Open a GitHub Discussion (preferred) or email rasgadocarlos2@gmail.com.
