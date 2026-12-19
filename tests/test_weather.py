from copy import deepcopy
from datetime import datetime, timedelta, timezone

import httpx
import pytest
from fastapi.testclient import TestClient

from api.main import app
from api.routes import weather

client = TestClient(app)


def valid_payload():
    today = datetime.now(timezone(timedelta(hours=1))).date()
    return {
        'latitude': 6.36, 'longitude': 5.65, 'timezone': 'Africa/Lagos',
        'daily_units': {'time': 'iso8601', 'temperature_2m_min': '°C', 'temperature_2m_max': '°C',
                        'precipitation_probability_max': '%', 'precipitation_sum': 'mm'},
        'daily': {'time': [today.isoformat(), (today + timedelta(days=1)).isoformat()],
                  'temperature_2m_min': [22.0, 23.0], 'temperature_2m_max': [32.0, 33.0],
                  'precipitation_probability_max': [20, None], 'precipitation_sum': [0.4, 0.0]},
    }


@pytest.fixture(autouse=True)
def reset_cache(monkeypatch):
    weather._cache.clear()
    monkeypatch.delenv('ENABLE_TEST_WEATHER', raising=False)
    yield
    weather._cache.clear()


def test_forecast_disabled_and_allowlisted_location(monkeypatch):
    assert client.get('/test-weather/forecast').status_code == 404
    monkeypatch.setenv('ENABLE_TEST_WEATHER', 'true')
    assert client.get('/test-weather/forecast?location=anywhere').status_code == 422


def test_forecast_validated_and_cached(monkeypatch):
    monkeypatch.setenv('ENABLE_TEST_WEATHER', 'true')
    requests = []
    def fake_get(url, **kwargs):
        requests.append((url, kwargs))
        return httpx.Response(200, json=valid_payload(), request=httpx.Request('GET', url))
    monkeypatch.setattr(weather.httpx, 'get', fake_get)
    first = client.get('/test-weather/forecast')
    assert first.status_code == 200
    body = first.json()
    assert body['source'] == 'Open-Meteo'
    assert body['location'] == 'Benin City area, Edo'
    assert body['days'][0]['precipitation_probability_pct'] == 20
    assert body['days'][1]['precipitation_probability_pct'] is None
    assert 'retrieved_at' in body and 'Africa/Lagos' == body['timezone']
    assert client.get('/test-weather/forecast').status_code == 200
    assert len(requests) == 1
    assert requests[0][0] == weather.PROVIDER_URL
    assert requests[0][1]['params']['latitude'] == 6.34
    assert requests[0][1]['params']['longitude'] == 5.63
    assert requests[0][1]['follow_redirects'] is False


@pytest.mark.parametrize('mutation', [
    lambda x: x.update(timezone='UTC'),
    lambda x: x.update(latitude=90),
    lambda x: x['daily_units'].update(precipitation_sum='inch'),
    lambda x: x['daily'].update(time=['2000-01-01', '2000-01-02']),
    lambda x: x['daily'].update(precipitation_probability_max=[101, 20]),
    lambda x: x['daily'].update(precipitation_sum=[-1, 0]),
    lambda x: x['daily'].update(temperature_2m_min=[50, 23]),
    lambda x: x['daily'].update(temperature_2m_max=[float('nan'), 33]),
    lambda x: x['daily'].update(temperature_2m_min=[True, 23]),
    lambda x: x['daily'].update(temperature_2m_min=[22]),
])
def test_invalid_forecasts_are_rejected(mutation):
    payload = deepcopy(valid_payload())
    mutation(payload)
    today = datetime.now(timezone(timedelta(hours=1))).date()
    with pytest.raises(ValueError):
        weather.validate_forecast(payload, weather.LOCATIONS['benin-city'], today)


def test_provider_failure_or_invalid_data_never_returns_fake_weather(monkeypatch):
    monkeypatch.setenv('ENABLE_TEST_WEATHER', 'true')
    def failure(url, **kwargs):
        raise httpx.ConnectError('offline')
    monkeypatch.setattr(weather.httpx, 'get', failure)
    response = client.get('/test-weather/forecast')
    assert response.status_code == 503
    assert 'unavailable' in response.json()['detail'].lower()
    invalid = valid_payload()
    invalid['daily']['time'] = ['2000-01-01', '2000-01-02']
    monkeypatch.setattr(weather.httpx, 'get', lambda url, **kwargs: httpx.Response(200, json=invalid, request=httpx.Request('GET', url)))
    assert client.get('/test-weather/forecast').status_code == 503
    assert not weather._cache


@pytest.mark.parametrize('location', ['benin-city', 'auchi', 'akure'])
def test_selected_area_sends_only_fixed_rounded_coordinates_and_caches_separately(monkeypatch, location):
    monkeypatch.setenv('ENABLE_TEST_WEATHER', 'true')
    calls = []
    def fake_get(url, **kwargs):
        coords = kwargs['params']
        calls.append((coords['latitude'], coords['longitude']))
        data = valid_payload()
        data['latitude'] = coords['latitude']
        data['longitude'] = coords['longitude']
        return httpx.Response(200, json=data, request=httpx.Request('GET', url))
    monkeypatch.setattr(weather.httpx, 'get', fake_get)
    place = weather.LOCATIONS[location]
    res = client.get(f'/test-weather/forecast?location={location}')
    assert res.status_code == 200
    assert res.json()['location'] == place['name']
    assert calls == [(place['latitude'], place['longitude'])]
    assert client.get(f'/test-weather/forecast?location={location}').status_code == 200
    assert len(calls) == 1


def test_forecast_cache_isolation_between_areas(monkeypatch):
    monkeypatch.setenv('ENABLE_TEST_WEATHER', 'true')
    calls = []
    def fake_get(url, **kwargs):
        coords = kwargs['params']
        calls.append(coords.copy())
        data = valid_payload()
        data['latitude'], data['longitude'] = coords['latitude'], coords['longitude']
        return httpx.Response(200, json=data, request=httpx.Request('GET', url))
    monkeypatch.setattr(weather.httpx, 'get', fake_get)
    assert 'Benin City' in client.get('/test-weather/forecast?location=benin-city').json()['location']
    assert 'Auchi' in client.get('/test-weather/forecast?location=auchi').json()['location']
    assert 'Akure' in client.get('/test-weather/forecast?location=akure').json()['location']
    assert len(calls) == 3
    assert len(weather._cache) == 3


def test_old_forecast_is_not_served_from_cache(monkeypatch):
    import time
    monkeypatch.setenv('ENABLE_TEST_WEATHER', 'true')
    weather._cache['benin-city'] = (time.monotonic(), {'days': [{'date': '2000-01-01'}]})
    monkeypatch.setattr(weather.httpx, 'get', lambda url, **kwargs: httpx.Response(200, json=valid_payload(), request=httpx.Request('GET', url)))
    result = client.get('/test-weather/forecast')
    assert result.status_code == 200
    assert result.json()['days'][0]['date'] != '2000-01-01'


def test_weather_guide_has_explicit_selection_and_safety_text():
    guide = client.get('/farmer-guide').text
    assert 'id="weather-area"' in guide
    assert 'value="benin-city"' in guide and 'value="auchi"' in guide and 'value="akure"' in guide
    assert 'highest hourly chance of precipitation' in guide
    assert 'not an official warning' in guide
    assert "window.addEventListener('offline'" in guide
