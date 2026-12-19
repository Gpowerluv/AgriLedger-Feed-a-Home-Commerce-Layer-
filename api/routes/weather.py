"""Opt-in, non-commercial forecast demo; not a warning or crop advisory."""
from datetime import date, datetime, timedelta, timezone
import math
import os
import threading
import time
from typing import Literal

import httpx
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel

router = APIRouter()
PROVIDER_URL = 'https://api.open-meteo.com/v1/forecast'
# Fixed approximate city centre only: no device geolocation or farm addresses sent.
LOCATIONS = {
    'benin-city': {'name': 'Benin City area, Edo', 'latitude': 6.34, 'longitude': 5.63},
    'auchi': {'name': 'Auchi area, Edo', 'latitude': 7.07, 'longitude': 6.26},
    'akure': {'name': 'Akure area, Ondo', 'latitude': 7.25, 'longitude': 5.19},
}
TTL_SECONDS = 600
_cache: dict[str, tuple[float, dict]] = {}
_lock = threading.Lock()


class ForecastDay(BaseModel):
    date: date
    minimum_c: float | None
    maximum_c: float | None
    precipitation_probability_pct: float | None
    precipitation_total_mm: float | None


class Forecast(BaseModel):
    location: str
    timezone: Literal['Africa/Lagos']
    retrieved_at: datetime
    source: Literal['Open-Meteo']
    days: list[ForecastDay]


def enabled():
    if os.getenv('ENABLE_TEST_WEATHER', '').lower() != 'true':
        raise HTTPException(status_code=404, detail='Test weather is not enabled')


def _number(value, low, high):
    if value is None:
        return None
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or not low <= value <= high:
        raise ValueError('invalid forecast number')
    return float(value)


def validate_forecast(data: object, requested: dict, today: date) -> list[dict]:
    """Validate structure, units, broad plausibility and dates, not forecast accuracy."""
    if not isinstance(data, dict) or data.get('timezone') != 'Africa/Lagos':
        raise ValueError('invalid timezone')
    latitude = _number(data.get('latitude'), -90, 90)
    longitude = _number(data.get('longitude'), -180, 180)
    if latitude is None or longitude is None or abs(latitude - requested['latitude']) > .25 or abs(longitude - requested['longitude']) > .25:
        raise ValueError('unexpected forecast location')
    daily, units = data.get('daily'), data.get('daily_units')
    expected = {'time': 'iso8601', 'temperature_2m_min': '°C', 'temperature_2m_max': '°C',
                'precipitation_probability_max': '%', 'precipitation_sum': 'mm'}
    if not isinstance(daily, dict) or not isinstance(units, dict) or any(units.get(k) != v for k, v in expected.items()):
        raise ValueError('unexpected units')
    if any(not isinstance(daily.get(k), list) or len(daily[k]) != 2 for k in expected):
        raise ValueError('invalid forecast length')
    results = []
    for i in range(2):
        if daily['time'][i] != (today + timedelta(days=i)).isoformat():
            raise ValueError('stale or out-of-order forecast')
        minimum = _number(daily['temperature_2m_min'][i], -50, 70)
        maximum = _number(daily['temperature_2m_max'][i], -50, 70)
        probability = _number(daily['precipitation_probability_max'][i], 0, 100)
        rainfall = _number(daily['precipitation_sum'][i], 0, 2000)
        if minimum is None and maximum is None and probability is None and rainfall is None:
            raise ValueError('empty forecast')
        if minimum is not None and maximum is not None and minimum > maximum:
            raise ValueError('invalid temperature range')
        results.append({'date': daily['time'][i], 'minimum_c': minimum, 'maximum_c': maximum,
                        'precipitation_probability_pct': probability, 'precipitation_total_mm': rainfall})
    return results


@router.get('/forecast', response_model=Forecast, dependencies=[Depends(enabled)])
def forecast(location: Literal['benin-city', 'auchi', 'akure'] = Query(default='benin-city')):
    # Serialize requests for the small demo cache to avoid repeated upstream calls.
    with _lock:
        now = datetime.now(timezone.utc)
        local_today = now.astimezone(timezone(timedelta(hours=1))).date()
        cached = _cache.get(location)
        if cached and time.monotonic() - cached[0] < TTL_SECONDS and cached[1]["days"][0]["date"] == local_today.isoformat():
            return cached[1]
        place = LOCATIONS[location]
        try:
            response = httpx.get(PROVIDER_URL, params={
                'latitude': place['latitude'], 'longitude': place['longitude'],
                'daily': 'temperature_2m_max,temperature_2m_min,precipitation_probability_max,precipitation_sum',
                'timezone': 'Africa/Lagos', 'forecast_days': 2,
            }, timeout=8, follow_redirects=False)
            response.raise_for_status()
            now = datetime.now(timezone.utc)
            days = validate_forecast(response.json(), place, now.astimezone(timezone(timedelta(hours=1))).date())
        except (httpx.HTTPError, ValueError, TypeError, KeyError):
            raise HTTPException(status_code=503, detail='Forecast unavailable. Check an official source.') from None
        result = {'location': place['name'], 'timezone': 'Africa/Lagos', 'retrieved_at': now,
                  'source': 'Open-Meteo', 'days': days}
        _cache[location] = (time.monotonic(), result)
        return result
