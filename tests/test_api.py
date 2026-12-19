import pytest
from fastapi.testclient import TestClient

from api.main import app
from api.repository import reset_repository_for_tests

client = TestClient(app)


@pytest.fixture(autouse=True)
def fresh_store():
    reset_repository_for_tests()
    yield


def _make_farm(client: TestClient) -> str:
    res = client.post(
        "/farms/",
        json={
            "name": "Oka Cluster Co-op",
            "location_state": "Edo",
            "cluster_area": "Benin City",
            "contact_phone": "+2348000000001",
        },
    )
    assert res.status_code == 201, res.text
    return res.json()["id"]


def _make_listing(client: TestClient, farm_id: str, qty: float = 500) -> str:
    res = client.post(
        "/listings/",
        json={
            "farm_id": farm_id,
            "crop_type": "Cassava",
            "quantity_kg": qty,
            "unit_price_ngn": 350,
            "moisture_pct": 13.0,
        },
    )
    assert res.status_code == 201, res.text
    return res.json()["id"]


def test_health() -> None:
    res = client.get("/health")
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "ok"
    assert body["store"] == "memory"
    assert "version" in body


def test_root_serves_marketplace() -> None:
    res = client.get("/")
    assert res.status_code == 200
    assert "AgriLedger" in res.text
    assert 'href="/account"' in res.text
    assert 'href="/account#signup"' in res.text
    assert 'href="/operator"' in res.text
    assert "Good food starts with a connection" in res.text
    operator = client.get("/operator")
    assert operator.status_code == 200
    assert "Connect your workspace" in operator.text
    assert 'href="/account"' in operator.text


def test_full_farm_to_analytics_flow() -> None:
    farm_id = _make_farm(client)
    listing_id = _make_listing(client, farm_id)

    order_res = client.post(
        "/orders/",
        json={
            "listing_id": listing_id,
            "buyer_name": "Benin Cold Hub",
            "buyer_type": "cold_hub",
            "quantity_kg": 200,
        },
    )
    assert order_res.status_code == 201, order_res.text
    order_data = order_res.json()
    order_id = order_data["id"]
    assert order_data["gross_amount_ngn"] == "70000.00"
    assert order_data["platform_fee_ngn"] == "3500.00"
    assert order_data["net_payout_ngn"] == "66500.00"

    escrow_res = client.patch(f"/orders/{order_id}/escrow", json={"escrow_status": "funded"})
    assert escrow_res.status_code == 200
    assert escrow_res.json()["escrow_status"] == "funded"

    telemetry_res = client.post(
        "/telemetry/",
        json={"listing_id": listing_id, "moisture_pct": 21.5, "ambient_temp_c": 32.0},
    )
    assert telemetry_res.status_code == 200
    assert telemetry_res.json()["risk_level"] == "high"
    assert telemetry_res.json()["alert"] is not None

    summary_res = client.get("/analytics/summary")
    assert summary_res.status_code == 200
    summary = summary_res.json()
    assert summary["total_farms"] == 1
    assert summary["total_orders"] == 1
    assert summary["platform_revenue_ngn"] == 3500.0
    assert summary["spoiled_lots"] == 0
    assert client.get(f"/listings/{listing_id}").json()["status"] == "reserved"


def test_listing_requires_existing_farm() -> None:
    res = client.post(
        "/listings/",
        json={
            "farm_id": "11111111-1111-1111-1111-111111111111",
            "crop_type": "Cassava",
            "quantity_kg": 100,
            "unit_price_ngn": 350,
        },
    )
    assert res.status_code == 404


def test_order_rejects_oversell_and_spoiled() -> None:
    farm_id = _make_farm(client)
    listing_id = _make_listing(client, farm_id, qty=100)

    over = client.post(
        "/orders/",
        json={"listing_id": listing_id, "buyer_name": "B", "buyer_type": "grocer", "quantity_kg": 101},
    )
    assert over.status_code == 400

    client.post("/telemetry/", json={"listing_id": listing_id, "moisture_pct": 25.0})
    spoiled = client.post(
        "/orders/",
        json={"listing_id": listing_id, "buyer_name": "B", "buyer_type": "grocer", "quantity_kg": 10},
    )
    assert spoiled.status_code == 400


def test_escrow_state_machine() -> None:
    farm_id = _make_farm(client)
    listing_id = _make_listing(client, farm_id)
    order_id = client.post(
        "/orders/",
        json={"listing_id": listing_id, "buyer_name": "B", "buyer_type": "grocer", "quantity_kg": 10},
    ).json()["id"]

    # pending -> released is illegal
    bad = client.patch(f"/orders/{order_id}/escrow", json={"escrow_status": "released"})
    assert bad.status_code == 400

    assert client.patch(f"/orders/{order_id}/escrow", json={"escrow_status": "funded"}).status_code == 200
    assert client.patch(f"/orders/{order_id}/escrow", json={"escrow_status": "released"}).status_code == 200
    # released is terminal
    terminal = client.patch(f"/orders/{order_id}/escrow", json={"escrow_status": "refunded"})
    assert terminal.status_code == 400


def test_pagination_and_filters() -> None:
    farm_id = _make_farm(client)
    _make_listing(client, farm_id)
    _make_listing(client, farm_id)

    all_listings = client.get("/listings/")
    assert len(all_listings.json()) == 2
    paged = client.get("/listings/?limit=1&offset=1")
    assert len(paged.json()) == 1
    filtered = client.get("/listings/?status=available&crop_type=cassava")
    assert len(filtered.json()) == 2
    none = client.get("/listings/?status=sold")
    assert len(none.json()) == 0


def test_telemetry_history() -> None:
    farm_id = _make_farm(client)
    listing_id = _make_listing(client, farm_id)
    client.post("/telemetry/", json={"listing_id": listing_id, "moisture_pct": 12.0})
    client.post("/telemetry/", json={"listing_id": listing_id, "moisture_pct": 16.0})
    res = client.get(f"/telemetry/?listing_id={listing_id}")
    assert res.status_code == 200
    assert len(res.json()) == 2
    assert res.json()[0]["risk_level"] == "moderate"
    page = client.get(f"/telemetry/?listing_id={listing_id}&limit=1&offset=1")
    assert len(page.json()) == 1
    assert page.json()[0]["risk_level"] == "low"
    assert client.get("/telemetry/?offset=-1").status_code == 422


def test_api_key_guard(monkeypatch) -> None:
    monkeypatch.setenv("AGRILEDGER_API_KEY", "test-secret")
    try:
        denied = client.post(
            "/farms/",
            json={"name": "X", "location_state": "Edo", "contact_phone": "+2348000000001"},
        )
        assert denied.status_code == 401
        allowed = client.post(
            "/farms/",
            json={"name": "X", "location_state": "Edo", "contact_phone": "+2348000000001"},
            headers={"X-API-Key": "test-secret"},
        )
        assert allowed.status_code == 201
        # Reads require the same key to protect personal and commercial data
        assert client.get("/farms/").status_code == 401
        assert client.get("/farms/", headers={"X-API-Key": "test-secret"}).status_code == 200
    finally:
        monkeypatch.delenv("AGRILEDGER_API_KEY", raising=False)


def test_sold_listing_is_readable_and_cannot_reopen() -> None:
    farm = _make_farm(client)
    listing = _make_listing(client, farm, qty=10)
    order = client.post('/orders/', json={'listing_id': listing, 'buyer_name': 'B', 'buyer_type': 'grocer', 'quantity_kg': 10})
    assert order.status_code == 201
    assert client.get(f'/listings/{listing}').json()['status'] == 'sold'
    assert client.patch(f'/listings/{listing}/status', json={'status': 'available'}).status_code == 400
    assert client.post('/orders/', json={'listing_id': listing, 'buyer_name': 'B', 'buyer_type': 'grocer', 'quantity_kg': 1}).status_code == 400


def test_quantity_precision_is_rejected() -> None:
    farm = _make_farm(client)
    response = client.post('/listings/', json={'farm_id': farm, 'crop_type': 'Cassava', 'quantity_kg': '0.001', 'unit_price_ngn': '3'})
    assert response.status_code == 422


def test_unrepresentable_order_rejected_without_reducing_stock() -> None:
    farm = _make_farm(client)
    listing_res = client.post('/listings/', json={
        'farm_id': farm, 'crop_type': 'Cassava',
        'quantity_kg': '9999999999.99', 'unit_price_ngn': '9999999999.99',
    })
    assert listing_res.status_code == 201
    listing = listing_res.json()['id']
    response = client.post('/orders/', json={
        'listing_id': listing, 'buyer_name': 'Test', 'buyer_type': 'grocer',
        'quantity_kg': '9999999999.99',
    })
    assert response.status_code == 400
    assert client.get(f'/listings/{listing}').json()['quantity_kg'] == '9999999999.99'
    assert client.get('/orders/').json() == []


def test_sub_kobo_order_rejected_without_reducing_stock() -> None:
    farm = _make_farm(client)
    listing = client.post('/listings/', json={
        'farm_id': farm, 'crop_type': 'Test', 'quantity_kg': '1.00', 'unit_price_ngn': '0.01',
    }).json()['id']
    response = client.post('/orders/', json={
        'listing_id': listing, 'buyer_name': 'Test', 'buyer_type': 'grocer', 'quantity_kg': '0.01',
    })
    assert response.status_code == 400
    assert client.get(f'/listings/{listing}').json()['quantity_kg'] == '1.00'


def test_console_security_headers() -> None:
    response = client.get('/operator')
    assert "connect-src 'self'" in response.headers['content-security-policy']
    assert response.headers['cache-control'] == 'no-store'


def test_concurrent_orders_cannot_oversell() -> None:
    from concurrent.futures import ThreadPoolExecutor
    farm = _make_farm(client)
    listing = _make_listing(client, farm, qty=10)
    payload = {'listing_id': listing, 'buyer_name': 'Test', 'buyer_type': 'grocer', 'quantity_kg': 10}
    with ThreadPoolExecutor(max_workers=2) as pool:
        responses = list(pool.map(lambda _: client.post('/orders/', json=payload), range(2)))
    assert sorted(r.status_code for r in responses) == [201, 400]
    assert len(client.get('/orders/').json()) == 1
    assert client.get(f'/listings/{listing}').json()['quantity_kg'] == '0.00'


def test_missing_resources_are_404():
    missing = '11111111-1111-1111-1111-111111111111'
    assert client.get(f'/farms/{missing}').status_code == 404
    assert client.get(f'/listings/{missing}').status_code == 404
    assert client.get(f'/orders/{missing}').status_code == 404
    assert client.post('/telemetry/', json={'listing_id': missing, 'moisture_pct': 12}).status_code == 404


def test_high_risk_listing_is_held_until_manual_review():
    farm = _make_farm(client)
    listing = client.post('/listings/', json={
        'farm_id': farm, 'crop_type': 'Test', 'quantity_kg': '10',
        'unit_price_ngn': '3', 'moisture_pct': 21,
    }).json()
    assert listing['status'] == 'reserved'
    listing_id = listing['id']
    order = {'listing_id': listing_id, 'buyer_name': 'Test', 'buyer_type': 'grocer', 'quantity_kg': 1}
    assert client.post('/orders/', json=order).status_code == 400
    assert client.post('/telemetry/', json={'listing_id': listing_id, 'moisture_pct': 10}).status_code == 200
    assert client.get(f'/listings/{listing_id}').json()['status'] == 'reserved'
    assert client.patch(f'/listings/{listing_id}/status', json={'status': 'available'}).status_code == 200
    assert client.post('/orders/', json=order).status_code == 201
    assert client.post('/telemetry/', json={'listing_id': listing_id, 'moisture_pct': 25}).json()['risk_level'] == 'high'
    assert client.get(f'/listings/{listing_id}').json()['status'] == 'reserved'
    assert client.patch(f'/listings/{listing_id}/status', json={'status': 'spoiled'}).status_code == 200
    assert client.get('/analytics/summary').json()['spoiled_lots'] == 1


def test_marketplace_is_opt_in_private_and_suppresses_unavailable(monkeypatch):
    monkeypatch.setenv('AGRILEDGER_API_KEY', 'secret')
    monkeypatch.setenv('ENABLE_PUBLIC_MARKETPLACE', 'true')
    headers = {'X-API-Key': 'secret'}
    farm = client.post('/farms/', headers=headers, json={
        'name': 'Private Farm', 'location_state': 'Edo', 'cluster_area': 'Secret area',
        'contact_phone': '123456789',
    }).json()['id']
    listing = client.post('/listings/', headers=headers, json={
        'farm_id': farm, 'crop_type': 'Cassava', 'quantity_kg': 10, 'unit_price_ngn': 50,
    }).json()['id']
    url = f'/public-marketplace/listings/{listing}/publication'
    assert client.get('/public-marketplace/listings').json() == []
    assert client.put(url, json={'published': True}).status_code == 401
    assert client.put(url, headers=headers, json={'published': True}).status_code == 204
    data = client.get('/public-marketplace/listings?crop=assa').json()
    assert len(data) == 1
    assert set(data[0]) == {'id', 'crop_type', 'quantity_kg', 'unit_price_ngn', 'location_state'}
    assert 'Private Farm' not in str(data) and '123456789' not in str(data) and 'Secret area' not in str(data)
    assert client.get('/public-marketplace/listings?crop=maize').json() == []
    assert client.get('/farms/').status_code == 401
    client.post('/telemetry/', headers=headers, json={'listing_id': listing, 'moisture_pct': 25})
    assert client.get('/public-marketplace/listings').json() == []
    client.patch(f'/listings/{listing}/status', headers=headers, json={'status': 'available'})
    assert len(client.get('/public-marketplace/listings').json()) == 1
    assert client.put(url, headers=headers, json={'published': False}).status_code == 204
    assert client.get('/public-marketplace/listings').json() == []
    assert client.put('/public-marketplace/listings/11111111-1111-1111-1111-111111111111/publication', headers=headers, json={'published': True}).status_code == 404


def test_marketplace_disabled_by_default(monkeypatch):
    monkeypatch.delenv('ENABLE_PUBLIC_MARKETPLACE', raising=False)
    assert client.get('/public-marketplace/listings').status_code == 404
    assert client.get('/marketplace').status_code == 200


def test_marketplace_publication_requires_configured_key(monkeypatch):
    monkeypatch.setenv('ENABLE_PUBLIC_MARKETPLACE', 'true')
    monkeypatch.delenv('AGRILEDGER_API_KEY', raising=False)
    farm = _make_farm(client)
    listing = _make_listing(client, farm)
    assert client.put(f'/public-marketplace/listings/{listing}/publication', json={'published': True}).status_code == 503
    assert client.get('/public-marketplace/listings').json() == []


def test_account_authentication_and_immutable_roles(monkeypatch):
    from uuid import uuid4
    import httpx
    from api.routes import accounts
    monkeypatch.setenv('ENABLE_ACCOUNTS', 'true')
    monkeypatch.setenv('SUPABASE_URL', 'https://test.supabase.co')
    monkeypatch.setenv('SUPABASE_PUBLISHABLE_KEY', 'publishable-test')
    ids = {'buyer-token': str(uuid4()), 'seller-token': str(uuid4())}
    def provider(method, path, **kwargs):
        if path == 'signup':
            return httpx.Response(200, json={'id': 'not-exposed'})
        if path.startswith('token?'):
            return httpx.Response(200, json={'access_token': 'buyer-token', 'expires_in': 3600, 'refresh_token': 'never-return'})
        token = kwargs.get('token')
        if token not in ids:
            return httpx.Response(401, json={})
        return httpx.Response(200, json={'id': ids[token], 'email_confirmed_at': '2026-01-01T00:00:00Z'})
    monkeypatch.setattr(accounts, 'provider_request', provider)
    creds = {'email': 'test@example.com', 'password': 'long-password'}
    assert client.post('/accounts/signup', json=creds).status_code == 202
    login = client.post('/accounts/login', json=creds)
    assert login.status_code == 200 and 'refresh_token' not in login.json()
    assert client.get('/accounts/profile').status_code == 401
    assert client.get('/accounts/profile', headers={'Authorization': 'Bearer forged'}).status_code == 401
    buyer = {'Authorization': 'Bearer buyer-token'}
    seller = {'Authorization': 'Bearer seller-token'}
    assert client.post('/accounts/profile', headers=buyer, json={'role': 'buyer'}).status_code == 200
    assert client.post('/accounts/profile', headers=buyer, json={'role': 'seller'}).status_code == 409
    assert client.get('/accounts/profile', headers=seller).status_code == 404
    assert client.post('/accounts/profile', headers=seller, json={'role': 'seller'}).json()['user_id'] == ids['seller-token']
    assert client.get('/accounts/profile', headers=buyer).json()['role'] == 'buyer'


def test_accounts_disabled_and_unconfigured(monkeypatch):
    monkeypatch.delenv('ENABLE_ACCOUNTS', raising=False)
    assert client.post('/accounts/login', json={'email': 'test@example.com', 'password': 'password1'}).status_code == 404
    monkeypatch.setenv('ENABLE_ACCOUNTS', 'true')
    monkeypatch.setenv('SUPABASE_URL', 'http://localhost')
    monkeypatch.setenv('SUPABASE_PUBLISHABLE_KEY', 'key')
    assert client.get('/accounts/profile', headers={'Authorization': 'Bearer test'}).status_code == 503


def test_account_unconfirmed_email_is_rejected(monkeypatch):
    import httpx
    from api.routes import accounts
    monkeypatch.setenv('ENABLE_ACCOUNTS', 'true')
    monkeypatch.setenv('SUPABASE_URL', 'https://test.supabase.co')
    monkeypatch.setenv('SUPABASE_PUBLISHABLE_KEY', 'test')
    monkeypatch.setattr(accounts, 'provider_request', lambda *a, **kw: httpx.Response(200, json={'id': '11111111-1111-1111-1111-111111111111', 'email_confirmed_at': None}))
    assert client.get('/accounts/profile', headers={'Authorization': 'Bearer test'}).status_code == 401


def test_owned_trade_order_cancellation_and_dispute(monkeypatch):
    from uuid import uuid4
    from api.routes.accounts import current_user
    from api.repository import get_repository
    monkeypatch.setenv('ENABLE_TEST_TRADING', 'true')
    buyer, other, seller, other_seller = uuid4(), uuid4(), uuid4(), uuid4()
    repo = get_repository()
    for uid, role in [(buyer, 'buyer'), (other, 'buyer'), (seller, 'seller'), (other_seller, 'seller')]:
        repo.create_account_profile(uid, role)
    current = [seller]
    app.dependency_overrides[current_user] = lambda: current[0]
    try:
        listing = client.post('/test-trading/listings', json={'crop': 'Yam', 'state': 'Edo', 'quantity_kg': '10', 'price_ngn': '100'})
        assert listing.status_code == 201, listing.text
        listing_id = listing.json()['id']
        current[0] = other_seller
        assert client.get('/test-trading/listings/mine').json() == []
        current[0] = buyer
        assert client.get('/test-trading/listings/mine').status_code == 403
        assert set(client.get('/test-trading/listings').json()[0]) == {'id', 'crop', 'state', 'quantity_kg', 'price_ngn', 'created_at'}
        request_id = str(uuid4())
        payload = {'listing_id': listing_id, 'quantity_kg': '6', 'request_id': request_id}
        first = client.post('/test-trading/orders', json=payload)
        assert first.status_code == 200, first.text
        order_id = first.json()['id']
        assert client.post('/test-trading/orders', json=payload).json()['id'] == order_id
        assert client.post('/test-trading/orders', json={**payload, 'quantity_kg': '5'}).status_code == 409
        assert client.post('/test-trading/orders', json={**payload, 'request_id': str(uuid4())}).status_code == 409
        current[0] = other
        assert client.get('/test-trading/orders').json() == []
        assert client.post(f'/test-trading/orders/{order_id}/cancel').status_code == 404
        assert client.post(f'/test-trading/orders/{order_id}/dispute', json={'reason': 'Test'}).status_code == 404
        current[0] = seller
        assert len(client.get('/test-trading/orders').json()) == 1
        assert client.post(f'/test-trading/orders/{order_id}/dispute', json={'reason': 'Test'}).status_code == 201
        assert client.get(f'/test-trading/orders/{order_id}/dispute').json()['reason'] == 'Test'
        current[0] = other
        assert client.get(f'/test-trading/orders/{order_id}/dispute').status_code == 404
        current[0] = buyer
        assert client.post(f'/test-trading/orders/{order_id}/cancel').status_code == 409
        assert client.post(f'/test-trading/orders/{order_id}/dispute', json={'reason': 'Again'}).status_code == 409
        second = client.post('/test-trading/orders', json={'listing_id': listing_id, 'quantity_kg': '4', 'request_id': str(uuid4())}).json()
        assert client.post(f"/test-trading/orders/{second['id']}/cancel").json()['status'] == 'cancelled'
        assert client.post(f"/test-trading/orders/{second['id']}/cancel").json()['status'] == 'cancelled'
        assert float(client.get('/test-trading/listings').json()[0]['quantity_kg']) == 4.0
    finally:
        app.dependency_overrides.clear()


def test_trade_concurrent_stock_reservation_and_same_request_id(monkeypatch):
    from concurrent.futures import ThreadPoolExecutor
    from uuid import uuid4
    from decimal import Decimal
    from api.repository import get_repository, ValidationError_
    from api.trading import trade_store
    repo = get_repository()
    store = trade_store(repo)
    seller, buyer1, buyer2 = uuid4(), uuid4(), uuid4()
    listing = store.create_listing(seller, {'crop': 'Yam', 'state': 'Edo', 'quantity_kg': Decimal('10'), 'price_ngn': Decimal('10')})
    request = uuid4()
    with ThreadPoolExecutor(max_workers=2) as pool:
        responses = list(pool.map(lambda _: store.place_order(buyer1, listing['id'], Decimal('5'), request), range(2)))
    assert responses[0]['id'] == responses[1]['id']
    def attempt(buyer):
        try:
            return store.place_order(buyer, listing['id'], Decimal('5'), uuid4())
        except ValidationError_:
            return None
    with ThreadPoolExecutor(max_workers=2) as pool:
        responses = list(pool.map(attempt, (buyer1, buyer2)))
    assert sum(x is not None for x in responses) == 1


def test_account_page_displays_login_and_signup():
    response = client.get('/account')
    assert response.status_code == 200
    assert 'id="signed-out"' in response.text
    assert 'id="login"' in response.text
    assert 'id="signup"' in response.text


def test_account_recovery_password_and_logout(monkeypatch):
    import httpx
    from api.routes import accounts
    calls = []
    monkeypatch.setenv('ENABLE_ACCOUNTS', 'true')
    monkeypatch.setenv('SUPABASE_URL', 'https://test.supabase.co')
    monkeypatch.setenv('SUPABASE_PUBLISHABLE_KEY', 'test')
    def provider(method, path, **kwargs):
        calls.append((method, path, kwargs))
        if path == 'recover':
            return httpx.Response(400, json={'error': 'not disclosed'})
        if path == 'user' and method == 'GET':
            if kwargs.get('token') != 'valid-recovery-token':
                return httpx.Response(401, json={})
            return httpx.Response(200, json={'id': '11111111-1111-1111-1111-111111111111', 'email_confirmed_at': '2026-01-01T00:00:00Z'})
        if path == 'user' and method == 'PUT':
            return httpx.Response(200, json={})
        if path == 'logout?scope=local':
            return httpx.Response(204)
        raise AssertionError(path)
    monkeypatch.setattr(accounts, 'provider_request', provider)
    recovery = client.post('/accounts/recover', json={'email': 'test@example.com'})
    assert recovery.status_code == 202
    assert recovery.json() == {'message': 'If the address is eligible, a recovery email will be sent.'}
    assert client.put('/accounts/password', json={'password': 'new-password'}).status_code == 401
    assert client.put('/accounts/password', headers={'Authorization': 'Bearer invalid'}, json={'password': 'new-password'}).status_code == 401
    auth = {'Authorization': 'Bearer valid-recovery-token'}
    assert client.put('/accounts/password', headers=auth, json={'password': 'short'}).status_code == 422
    assert client.put('/accounts/password', headers=auth, json={'password': 'new-password'}).status_code == 204
    assert calls[-1] == ('PUT', 'user', {'token': 'valid-recovery-token', 'body': {'password': 'new-password'}})
    assert client.post('/accounts/logout', headers=auth).status_code == 204
    assert calls[-1][1] == 'logout?scope=local'
    assert client.post('/accounts/logout').status_code == 401


def test_recovery_service_failures_do_not_appear_successful(monkeypatch):
    import httpx
    from api.routes import accounts
    monkeypatch.setenv('ENABLE_ACCOUNTS', 'true')
    monkeypatch.setenv('SUPABASE_URL', 'https://test.supabase.co')
    monkeypatch.setenv('SUPABASE_PUBLISHABLE_KEY', 'test')
    monkeypatch.setattr(accounts, 'provider_request', lambda *a, **kw: httpx.Response(503))
    assert client.post('/accounts/recover', json={'email': 'test@example.com'}).status_code == 503
    assert client.post('/accounts/logout', headers={'Authorization': 'Bearer test'}).status_code == 503


def test_recovery_page_removes_tokens_from_url():
    text = client.get('/account').text
    assert 'id="recover"' in text
    assert 'id="reset-form"' in text
    assert "history.replaceState(null,'',location.pathname+location.search)" in text


def test_farmer_guided_listing_and_privacy_copy():
    html = client.get('/account').text
    for element in ('id="wizard-0"', 'id="wizard-4"', 'id="listen-help"', 'id="draft-save"', 'id="draft-clear"'):
        assert element in html
    assert 'stored on this device—not sent' in html
    assert 'not a weather forecast or a food-safety decision' in html
    assert 'No payment will be taken' in html


def test_farmer_guide_is_separate_and_worker_is_scoped():
    page = client.get('/farmer-guide')
    assert page.status_code == 200
    assert "this guide only" in page.text
    assert 'will not work offline' in page.text
    assert "connect-src 'self'" in page.headers['content-security-policy']
    worker = client.get('/farmer-guide-sw.js')
    assert worker.status_code == 200
    assert 'javascript' in worker.headers['content-type']
    assert '/test-trading' not in worker.text
    assert "url.pathname !== GUIDE" in worker.text
    assert 'href="/farmer-guide"' in client.get('/').text


def test_offline_worker_only_caches_public_guide():
    import shutil
    import subprocess
    if not shutil.which('node'):
        pytest.skip('Node is required for service-worker isolation test')
    subprocess.run(['node', 'tests/offline_worker_check.cjs'], check=True, timeout=15)


def test_trade_lists_show_most_recent_first_and_limit_to_100(monkeypatch):
    from uuid import uuid4
    from decimal import Decimal
    from api.repository import get_repository
    from api.trading import trade_store
    store = trade_store(get_repository())
    seller, buyer = uuid4(), uuid4()
    ids = []
    for i in range(101):
        listing = store.create_listing(seller, {'crop': str(i), 'state': 'Edo', 'quantity_kg': Decimal('2'), 'price_ngn': Decimal('1')})
        ids.append(listing['id'])
        store.place_order(buyer, listing['id'], Decimal('1'), uuid4())
    assert len(store.my_listings(seller)) == len(store.browse()) == len(store.my_orders(buyer)) == 100
    assert store.my_listings(seller)[0]['id'] == ids[-1]
    assert store.browse()[0]['id'] == ids[-1]
    assert store.my_orders(buyer)[0]['listing_id'] == ids[-1]
    assert all(item['id'] != ids[0] for item in store.browse())


def test_bearer_auth_and_role_enforced_for_test_trading(monkeypatch):
    import httpx
    from uuid import uuid4
    from api.routes import accounts
    from api.repository import get_repository
    seller, buyer, stranger = uuid4(), uuid4(), uuid4()
    users = {'seller': seller, 'buyer': buyer, 'stranger': stranger}
    for key, value in {'ENABLE_ACCOUNTS': 'true', 'ENABLE_TEST_TRADING': 'true', 'SUPABASE_URL': 'https://test.supabase.co', 'SUPABASE_PUBLISHABLE_KEY': 'test'}.items():
        monkeypatch.setenv(key, value)
    def provider(method, path, *, token=None, body=None):
        if token not in users:
            return httpx.Response(401)
        return httpx.Response(200, json={'id': str(users[token]), 'email_confirmed_at': '2026-01-01T00:00:00Z'})
    monkeypatch.setattr(accounts, 'provider_request', provider)
    repo = get_repository()
    repo.create_account_profile(seller, 'seller')
    repo.create_account_profile(buyer, 'buyer')
    repo.create_account_profile(stranger, 'buyer')
    headers = lambda who: {'Authorization': f'Bearer {who}'}
    data = {'crop':'Yam', 'state':'Edo', 'quantity_kg':'4', 'price_ngn':'100'}
    assert client.post('/test-trading/listings', json=data).status_code == 401
    assert client.post('/test-trading/listings', headers=headers('invalid'), json=data).status_code == 401
    assert client.post('/test-trading/listings', headers=headers('buyer'), json=data).status_code == 403
    listing = client.post('/test-trading/listings', headers=headers('seller'), json=data).json()
    order = client.post('/test-trading/orders', headers=headers('buyer'), json={'listing_id': listing['id'], 'quantity_kg': '2', 'request_id': str(uuid4())}).json()
    assert client.get('/test-trading/orders', headers=headers('stranger')).json() == []
    assert client.post(f"/test-trading/orders/{order['id']}/cancel", headers=headers('stranger')).status_code == 404
    assert client.post(f"/test-trading/orders/{order['id']}/dispute", headers=headers('stranger'), json={'reason':'test'}).status_code == 404
    assert len(client.get('/test-trading/orders', headers=headers('seller')).json()) == 1
    assert client.post(f"/test-trading/orders/{order['id']}/cancel", headers=headers('buyer')).json()['status'] == 'cancelled'


def test_seller_updates_available_stock_and_price_without_altering_orders(monkeypatch):
    from decimal import Decimal
    from uuid import uuid4
    from api.routes.accounts import current_user
    from api.repository import get_repository
    monkeypatch.setenv('ENABLE_TEST_TRADING', 'true')
    seller, other, buyer = uuid4(), uuid4(), uuid4()
    repo = get_repository()
    for uid, role in [(seller, 'seller'), (other, 'seller'), (buyer, 'buyer')]:
        repo.create_account_profile(uid, role)
    current = [seller]
    app.dependency_overrides[current_user] = lambda: current[0]
    try:
        listing = client.post('/test-trading/listings', json={'crop':'Yam', 'state':'Edo', 'quantity_kg':'10', 'price_ngn':'100'}).json()
        path = '/test-trading/listings/' + listing['id']
        current[0] = buyer
        order = client.post('/test-trading/orders', json={'listing_id':listing['id'], 'quantity_kg':'4', 'request_id':str(uuid4())}).json()
        assert client.patch(path, json={'quantity_kg':'0', 'price_ngn':'200', 'expected_quantity_kg':'6', 'expected_price_ngn':'100'}).status_code == 403
        current[0] = other
        assert client.patch(path, json={'quantity_kg':'0', 'price_ngn':'200', 'expected_quantity_kg':'6', 'expected_price_ngn':'100'}).status_code == 404
        current[0] = seller
        for quantity, price in [('-1','200'), ('1','0'), ('NaN','200')]:
            assert client.patch(path, json={'quantity_kg':quantity, 'price_ngn':price, 'expected_quantity_kg':'6', 'expected_price_ngn':'100'}).status_code == 422
        assert client.patch(path, json={'quantity_kg':'0', 'price_ngn':'200', 'expected_quantity_kg':'10', 'expected_price_ngn':'100'}).status_code == 409
        response = client.patch(path, json={'quantity_kg':'0', 'price_ngn':'200', 'expected_quantity_kg':'6', 'expected_price_ngn':'100'})
        assert response.status_code == 200
        current[0] = buyer
        assert client.get('/test-trading/listings').json() == []
        assert Decimal(client.get('/test-trading/orders').json()[0]['total_ngn']) == Decimal('400')
        assert client.post('/test-trading/orders/'+order['id']+'/cancel').status_code == 200
        result = client.get('/test-trading/listings').json()[0]
        assert Decimal(result['quantity_kg']) == Decimal('4')
        assert Decimal(result['price_ngn']) == Decimal('200')
    finally:
        app.dependency_overrides.clear()
