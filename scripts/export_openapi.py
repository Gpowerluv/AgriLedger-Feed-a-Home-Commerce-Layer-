import json

import sys
from pathlib import Path

# Running this as `python scripts/<name>.py` puts scripts/ on sys.path, not the
# repository root, so `import api` would fail. Add the root explicitly.
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from api.main import app  # noqa: E402


def main() -> None:
    out_path = Path(__file__).resolve().parent.parent / "docs" / "openapi.json"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(app.openapi(), indent=2), encoding="utf-8")
    print(f"Exported OpenAPI schema to {out_path}")


if __name__ == "__main__":
    main()