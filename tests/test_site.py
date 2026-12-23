"""Guards on the published site: the landing page must not drift from the API
spec it advertises, and the contact address must never sit in the HTML source.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
INDEX = ROOT / "web" / "index.html"
PILOT_PACK = ROOT / "web" / "pilot-pack.html"
SPEC = ROOT / "docs" / "openapi.json"

VERBS = ("get", "post", "patch", "put", "delete")


def _spec_operations() -> list[tuple[str, str]]:
    spec = json.loads(SPEC.read_text(encoding="utf-8"))
    ops: list[tuple[str, str]] = []
    for path, methods in spec["paths"].items():
        for method in methods:
            if method in VERBS:
                ops.append((method, path))
    return ops


def test_api_card_on_landing_page_matches_openapi_spec() -> None:
    """The API surface card is derived from docs/openapi.json, not typed by hand."""
    html = INDEX.read_text(encoding="utf-8")
    card = re.findall(
        r'<span class="verb (\w+)">\w+</span><code>([^<]+)</code>', html
    )

    # Order in the card is a presentation choice; the set of operations must match.
    assert sorted(card) == sorted(_spec_operations()), (
        "web/index.html API card has drifted from docs/openapi.json — "
        f"page has {len(card)} rows, spec has {len(_spec_operations())} operations"
    )


def test_api_card_heading_states_the_real_count() -> None:
    html = INDEX.read_text(encoding="utf-8")
    paths = len(json.loads(SPEC.read_text(encoding="utf-8"))["paths"])
    ops = len(_spec_operations())

    words = {
        8: "Eight", 9: "Nine", 10: "Ten", 11: "Eleven",
        12: "Twelve", 13: "Thirteen", 14: "Fourteen",
    }
    heading = f"{words[ops]} operations across {words[paths].lower()} paths"
    assert heading in html, f"landing page should claim '{heading}'"


CONSOLE = ROOT / "web" / "console.html"


def test_console_is_a_working_operator_surface() -> None:
    """The console must offer real controls and graphics, not just forms."""
    html = CONSOLE.read_text(encoding="utf-8")

    assert html.count("<canvas") == 3, "expected the bar, donut and gauge canvases"
    for canvas_id in ("cvBars", "cvDonut", "cvGauge"):
        assert f'id="{canvas_id}"' in html

    # bulk actions and exports exist and are wired
    for control in ("refreshBtn", "healthBtn", "seedBtn", "fundAllBtn",
                    "releaseAllBtn", "exportBtn", "copyBtn", "clearBtn", "tabExport"):
        assert f'id="{control}"' in html, f"missing control: {control}"

    # four tables behind tabs
    for tab in ("orders", "lots", "farms", "telemetry"):
        assert f'data-tab="{tab}"' in html, f"missing tab: {tab}"


def test_console_mirrors_the_api_fee_and_risk_rules() -> None:
    """Demo mode must not invent different economics from the service."""
    html = CONSOLE.read_text(encoding="utf-8")

    assert "FEE_RATE = 0.05" in html
    # escrow state machine and the labelled test reference, mirrored from the API
    assert 'pending: ["funded", "refunded"]' in html
    assert 'released: [], refunded: []' in html
    assert '"PSK_TEST_"' in html
    # cluster workspaces: the ledger is scoped by (state, cluster_area)
    assert 'id="wsSelect"' in html and 'id="scopeBar"' in html
    assert "function applyScope()" in html and "function listClusters()" in html
    # same thresholds as api/routes/telemetry.py
    assert "pct >= 20" in html and "pct >= 15" in html
    # same escrow state machine
    for state in ("pending", "funded", "released", "refunded"):
        assert state in html


def test_console_populates_itself() -> None:
    """An empty console shows none of what it can do — it seeds one trade on boot."""
    html = CONSOLE.read_text(encoding="utf-8")
    assert "seeding one demo trade" in html
    assert "MODE === \"demo\" && !db.farms.length && !db.orders.length" in html


def test_console_persists_and_filters() -> None:
    """Work survives a reload, and the tables can be searched."""
    html = CONSOLE.read_text(encoding="utf-8")
    assert 'STORE_KEY = "agriledger.console.v1"' in html
    assert "function saveDb()" in html and "function loadDb()" in html
    assert 'id="filterBox"' in html
    assert 'id="resetDataBtn"' in html


def test_console_suite_is_wired_into_ci() -> None:
    """The jsdom suite ships with the repo and CI actually runs it."""
    root = Path(__file__).resolve().parent.parent
    for rel in ("tests/js/harness.mjs", "tests/js/demo.test.mjs",
                "tests/js/live.test.mjs", "tests/js/package-lock.json"):
        assert (root / rel).is_file(), rel
    workflow = (root / ".github/workflows/console.yml").read_text(encoding="utf-8")
    assert "node demo.test.mjs" in workflow
    assert "node live.test.mjs" in workflow
    assert "BASE_URL" in workflow


def test_console_has_no_external_dependencies() -> None:
    """It has to run from a static host with no network."""
    html = CONSOLE.read_text(encoding="utf-8")
    external = re.findall(r'(?:src|href)="(https?://[^"]+)"', html)
    assert not external, f"external asset referenced: {external}"


def test_contact_address_is_not_a_literal_in_served_html() -> None:
    """The address is assembled at runtime; it must not appear in the source."""
    for page in (INDEX, PILOT_PACK):
        html = page.read_text(encoding="utf-8")
        assert "@gmail.com" not in html, f"{page.name} leaks the contact address"


def test_pilot_pack_exists_and_is_linked() -> None:
    """The investor CTA promises a pack — it must be present and reachable."""
    assert PILOT_PACK.exists()
    assert "./pilot-pack.html" in INDEX.read_text(encoding="utf-8")


def test_workspace_populates_itself_on_first_view() -> None:
    """The demo must not sit at ₦0 / 0 orders until someone presses Run."""
    html = INDEX.read_text(encoding="utf-8")

    assert "armAutoDemo" in html, "no first-view autoplay"
    # autoplay must be one-shot, so Reset is not fought by a replay
    assert "autoRan" in html
    assert "if (autoRan || running || S.lot || S.orders.length) return;" in html
    # a click in the workspace must cancel a pending autoplay
    assert "autoPending" in html and "clearTimers();" in html


def test_workspace_can_launch_full_screen() -> None:
    """The demo opens as a real app: launch entry point, exit, and a #app deep link."""
    html = INDEX.read_text(encoding="utf-8")

    assert 'id="launchBtn"' in html, "no launch entry point on the demo"
    assert 'id="exitBtn"' in html, "launched workspace cannot be closed"
    assert "body.app-live" in html, "launch mode styles missing"
    # the hidden exit button must beat `.btn { display: inline-flex }`
    assert "#exitBtn[hidden]{display:none}" in html
    # arriving on /#app should open straight into the workspace
    assert 'location.hash === "#app"' in html
    # Escape closes it
    assert '"Escape"' in html


def test_every_demo_control_has_an_action_handler() -> None:
    """No dead buttons: each step button in the rail is wired to a handler."""
    html = INDEX.read_text(encoding="utf-8")
    steps = re.findall(r'<button[^>]*id="(s[1-5])"', html)
    assert len(steps) == 5, f"expected 5 step buttons, found {steps}"
    for handler in ("publish", "placeOrder", "fund", "telemetry", "release"):
        assert f"function {handler}(" in html, f"{handler} handler missing"
