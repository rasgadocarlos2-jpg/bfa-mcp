# Deployment

Three targets, in increasing order of complexity.

## 1. Local (stdio) — Claude Desktop / Cursor

Current default. Runs as a subprocess of the AI client.

### Install
```bash
git clone https://github.com/rasgadocarlos2-jpg/bfa-mcp.git
cd bfa-mcp
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -e .
```

### Configure Claude Desktop
Edit `claude_desktop_config.json`:
```json
{
  "mcpServers": {
    "bfa": {
      "command": "python",
      "args": ["/absolute/path/to/bfa-mcp/server.py"]
    }
  }
}
```

Restart Claude Desktop. Verify the server appears in the MCP server list.

### Environment variables
| Variable | Default | Purpose |
|---|---|---|
| `BFA_MODE` | `mock` | `mock` or `official` |
| `BFA_OFFICIAL_AUTHORIZED` | — | Must be `true` to arm OFFICIAL mode |
| `BFA_CLIENT_ID` | — | OAuth client id (OFFICIAL only) |
| `BFA_CLIENT_SECRET` | — | OAuth secret (OFFICIAL only) |
| `BFA_DEFAULT_LAT` | `-8.814` | Default latitude for branch search |
| `BFA_DEFAULT_LNG` | `13.233` | Default longitude |

See `.env.example`.

## 2. Docker

For reproducible local runs and isolated sandboxes.

### Build
```bash
docker build -t bfa-mcp:latest .
```

### Run (stdio, interactive)
```bash
docker run -i --rm \
  -e BFA_MODE=mock \
  -v "$HOME/.bfa-mcp:/root/.bfa-mcp" \
  bfa-mcp:latest
```

The volume mount preserves the SQLite state between runs.

## 3. Remote HTTPS (future, M3)

To expose the server to ChatGPT or any remote MCP client, wrap in FastAPI with SSE transport.

### Reference deploy (planned)
```
fly.io / railway / render
  ├─ FastAPI wrapper
  │   ├─ /mcp (SSE endpoint)
  │   ├─ /health
  │   └─ /metrics
  ├─ bfa-mcp server
  └─ SQLite on persistent volume (or Postgres)

Edge:
  ├─ HTTPS (Let's Encrypt)
  ├─ Rate limiting
  ├─ API key auth (demo) / OAuth (prod)
  └─ WAF
```

Not implemented yet. Scope is M3 on the [ROADMAP](ROADMAP.md).

## Operational notes

### State directory
- `~/.bfa-mcp/state.db` — SQLite, WAL journaling
- `~/.bfa-mcp/state.db-wal`, `.db-shm` — WAL files (SQLite temp)
- Permissions: 600 (file), 700 (dir) on Unix; best-effort on Windows

### Backups
For demos / personal use, no backup needed (state is simulated).
For any production-adjacent use:
- Daily `sqlite3 state.db ".backup bfa-mcp-$(date +%F).db"`
- Rotate weekly

### Observability
Currently logs to stderr via standard Python logging. For production:
- Wrap with `structlog` for structured JSON
- Ship to a sink (Loki, ELK, CloudWatch)

### Health checks
No health endpoint yet. For HTTPS deployment, implement `/health` returning `{status: "ok", mode: "mock", version: "1.2.0"}`.

## Common issues

### `ModuleNotFoundError: No module named 'mcp.server.fastmcp'`
You have `mcp>=2.0.0`. Downgrade: `pip install 'mcp<2.0.0'`.

### Server appears in config but tools don't show up
Restart the AI client fully. Check logs: `~/Library/Logs/Claude/` (macOS) or `%APPDATA%\Claude\logs\` (Windows).

### `RuntimeError: BFA_MODE=official requer BFA_OFFICIAL_AUTHORIZED=true`
By design. OFFICIAL mode is gated. Use `BFA_MODE=mock` unless you have written BFA authorization.

### Permission denied writing state.db
Check `~/.bfa-mcp/` permissions. Should be `700`. Owner must be the running user.
