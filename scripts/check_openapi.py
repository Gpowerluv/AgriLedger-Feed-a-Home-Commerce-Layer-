import json
from pathlib import Path

from api.main import app


def main() -> None:
    spec_path = Path(__file__).resolve().parent.parent / "docs" / "openapi.json"
    if not spec_path.exists():
        print("docs/openapi.json not found. Run: python scripts/export_openapi.py")
        raise SystemExit(1)

    current = json.dumps(app.openapi(), indent=2, sort_keys=True)
    saved = json.dumps(json.loads(spec_path.read_text(encoding="utf-8")), indent=2, sort_keys=True)
    if current != saved:
        print("docs/openapi.json is out of date. Re-run: python scripts/export_openapi.py")
        raise SystemExit(1)

    print("OpenAPI schema is up to date.")


if __name__ == "__main__":
    main()