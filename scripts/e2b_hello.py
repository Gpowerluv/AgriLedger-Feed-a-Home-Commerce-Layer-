"""Minimal E2B example — boot a sandbox and run a command inside it.

Usage
-----
    python scripts/e2b_hello.py

Reads ``E2B_API_KEY`` from the environment, loading ``.env`` from the project
root first (that file is gitignored). The sandbox is deliberately left to
expire at its default timeout — we never call ``.kill()``.

Docs: https://docs.e2b.dev/
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
ENV_FILE = ROOT / ".env"
CONSOLE_URL = "https://console.e2b.dev/project/agriledger/keys"

COMMAND = 'echo "Hello from E2B"'


def load_key() -> str:
    """Load .env, then validate E2B_API_KEY without ever printing it."""
    if ENV_FILE.exists():
        load_dotenv(ENV_FILE)
    else:
        load_dotenv()  # fall back to a .env in the current working directory

    key = os.getenv("E2B_API_KEY", "").strip()

    if not key:
        sys.exit(
            "\n  E2B_API_KEY is not set.\n"
            "\n  To fix this:\n"
            f"    1. Create a key at {CONSOLE_URL}\n"
            f"    2. Save it in {ENV_FILE.relative_to(ROOT)} (already gitignored):\n"
            "         E2B_API_KEY=e2b_...\n"
            "    3. Re-run: python scripts/e2b_hello.py\n"
            "\n  Notes:\n"
            "    - The secret starts with 'e2b_' and is shown only once.\n"
            "    - A key ID will not work — use the full secret.\n"
            "    - Never paste the key into chat, a commit, or a screenshot.\n"
        )

    if not key.startswith("e2b_"):
        sys.exit(
            "\n  E2B_API_KEY does not look like a full-access key.\n"
            "  The secret starts with 'e2b_'; a key ID will not work.\n"
            f"  Create a new one at {CONSOLE_URL}\n"
        )

    return key


def main() -> int:
    load_key()

    from e2b import Sandbox  # imported after the key check so the error path is clean

    print("Creating sandbox (default template, default timeout)...")
    try:
        sandbox = Sandbox.create()
    except Exception as exc:  # noqa: BLE001
        detail = str(exc)
        lowered = detail.lower()
        if any(t in lowered for t in ("tls", "connect", "connection", "timeout")):
            print(
                "\n  Could not reach the E2B API.\n"
                f"  Detail: {detail[:200]}\n"
                "\n  This is a network/egress problem, not a key problem. The API\n"
                "  endpoint must be reachable from wherever this script runs.\n"
                f"  Endpoint: https://api.e2b.app  |  Console: {CONSOLE_URL}\n"
            )
        elif "auth" in lowered or "401" in lowered or "403" in lowered:
            print(
                "\n  E2B rejected the API key.\n"
                "  Use the full secret (starts with 'e2b_'), not a key ID.\n"
                f"  Issue a new key at {CONSOLE_URL}\n"
            )
        else:
            print(f"\n  Sandbox creation failed: {type(exc).__name__}: {detail[:300]}\n")
        return 1

    # Print the ID immediately — it is the useful handle even if the command fails.
    print(f"Sandbox ID: {sandbox.sandbox_id}")

    try:
        result = sandbox.commands.run(COMMAND)
    except Exception as exc:  # noqa: BLE001 - show the real cause to the operator
        print(f"Command failed: {type(exc).__name__}: {exc}")
        return 1

    print(f"\n$ {COMMAND}")
    print(result.stdout.rstrip())
    if result.stderr:
        print(f"stderr: {result.stderr.rstrip()}")
    print(f"exit code: {result.exit_code}")

    # Intentionally no sandbox.kill(): it expires on its own default timeout.
    print("\nSandbox left running — it will expire at its default timeout.")
    print(f"Re-run with: python scripts/e2b_hello.py")
    return 0 if result.exit_code == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
