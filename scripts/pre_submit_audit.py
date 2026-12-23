from pathlib import Path

REQUIRED_FILES = [
    "README.md",
    "requirements.txt",
    "Dockerfile",
    "render.yaml",
    "data/schema.sql",
    "data/seed_edo_ondo.sql",
    "api/main.py",
    "api/db.py",
    "api/db_supabase.py",
    "api/models.py",
    "api/alerts.py",
    "api/routes/farms.py",
    "api/routes/listings.py",
    "api/routes/orders.py",
    "api/routes/telemetry.py",
    "api/routes/analytics.py",
    "tests/test_api.py",
    "tests/js/demo.test.mjs",
    "tests/js/live.test.mjs",
    ".github/workflows/console.yml",
    "docs/pitch-deck-slides.md",
    "docs/pitch-deck-script.md",
    "docs/pilot-loi-template.md",
    "docs/financial_model_12m.csv",
    "docs/submission-checklist.md",
]


def main() -> None:
    root = Path(__file__).resolve().parent.parent
    missing = [rel for rel in REQUIRED_FILES if not (root / rel).exists()]
    if missing:
        print("Missing files:")
        for rel in missing:
            print(f"  - {rel}")
        raise SystemExit(1)
    print(f"Audit passed: all {len(REQUIRED_FILES)} required files are present.")


if __name__ == "__main__":
    main()