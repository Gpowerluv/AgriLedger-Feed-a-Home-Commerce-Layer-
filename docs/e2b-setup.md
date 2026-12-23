# E2B Sandbox Setup

Minimal integration for running commands in an [E2B](https://docs.e2b.dev/) cloud sandbox.

## Install

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements-e2b.txt   # e2b + python-dotenv
```

Kept separate from `requirements.txt` so the production API image stays lean.

## Add your key

1. Create a key at <https://console.e2b.dev/project/agriledger/keys>
2. Copy the **secret** — it starts with `e2b_` and is **shown only once**
3. Save it in `.env` at the project root (already gitignored):

```bash
cp .env.example .env
# then edit .env:
E2B_API_KEY=e2b_...
```

A **key ID will not work** — only the full secret authenticates.

## Run

```bash
python scripts/e2b_hello.py   # or: make e2b
```

It creates a sandbox with the default template and default timeout, prints the
**sandbox ID**, runs `echo "Hello from E2B"` inside it, and prints stdout and
the exit code. The sandbox is **not** killed — it expires on its own default
timeout.

## Security

- `.env` is gitignored. Never commit it, paste the key into chat, or log it.
- `scripts/e2b_hello.py` never prints the key; it only validates the `e2b_` prefix.
- Rotate/revoke keys from the console if one is ever exposed.

## Troubleshooting

| Symptom | Cause |
|---|---|
| `E2B_API_KEY is not set` | No `.env`, or the file is in the wrong directory |
| `does not look like a full-access key` | You saved a key ID (`k_...`) instead of the secret (`e2b_...`) |
| `Could not reach the E2B API` / `tls handshake eof` | Egress to `api.e2b.app` is blocked by the network the script runs in |
