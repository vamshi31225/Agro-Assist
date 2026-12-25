from datetime import datetime
import hashlib
import json
import socket
import urllib.error
import urllib.parse
import urllib.request
from django.core.cache import cache
from accounts.validators import clean_text

GEOCODING_URL = 'https://geocoding-api.open-meteo.com/v1/search'
FORECAST_URL = 'https://api.open-meteo.com/v1/forecast'
API_TIMEOUT_SECONDS = 12
GEOCODE_CACHE_TTL = 24 * 60 * 60
WEATHER_CACHE_TTL = 15 * 60


def map_weather_code(code):
    """Maps Open-Meteo WMO weather codes to simple English labels and icon keys."""
    if code == 0:
        return 'Sunny', 'sun'
    if code in (1, 2):
        return 'Partly Cloudy', 'partly_cloudy'
    if code == 3:
        return 'Cloudy', 'cloudy'
    if code in (45, 48):
        return 'Foggy', 'fog'
    if code in (51, 53, 55, 56, 57):
        return 'Light Rain', 'rain'
    if code in (61, 63, 65, 66, 67, 80, 81, 82):
        return 'Rainy', 'rain'
    if code in (71, 73, 75, 77, 85, 86):
        return 'Snow', 'snow'
    if code in (95, 96, 99):
        return 'Thunderstorm', 'thunder'
    return 'Cloudy', 'cloudy'


def _fetch_json(url, timeout=API_TIMEOUT_SECONDS):
    req = urllib.request.Request(
        url,
        headers={'Accept': 'application/json', 'User-Agent': 'AgroAssist/1.0'},
        method='GET',
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode('utf-8'))


def _matches_region(expected, actual):
    exp = clean_text(expected).lower()
    act = clean_text(actual).lower()
    if not exp or not act:
        return False
    return exp == act or exp in act or act in exp


def geocode_village(village, district, state):
    """
    Identifies coordinates for (village, district, state) using Open-Meteo Geocoding.
    Rejects if no result matches both district and state.
    """
    norm_key = hashlib.sha256(
        f'{village.lower()}|{district.lower()}|{state.lower()}'.encode('utf-8')
    ).hexdigest()
    cache_key = f'agro_geo_v1:{norm_key}'

    try:
        cached = cache.get(cache_key)
        if isinstance(cached, dict) and cached.get('ok'):
            return cached
    except Exception:
        pass

    params = urllib.parse.urlencode({
        'name': village,
        'count': 10,
        'language': 'en',
        'format': 'json',
        'countryCode': 'IN',
    })
    data = _fetch_json(f'{GEOCODING_URL}?{params}')
    results = data.get('results') or []

    matched = None
    for item in results:
        if _matches_region(state, item.get('admin1', '')) and _matches_region(
            district, item.get('admin2', '')
        ):
            matched = item
            break

    if not matched:
        return {
            'ok': False,
            'code': 'location_not_found',
            'error': f'Could not find weather coordinates for {village}, {district}, {state}.',
        }

    lat = matched.get('latitude')
    lon = matched.get('longitude')
    if lat is None or lon is None:
        return {
            'ok': False,
            'code': 'location_not_found',
            'error': 'Weather coordinates are unavailable for your saved village.',
        }

    out = {'ok': True, 'latitude': float(lat), 'longitude': float(lon)}
    try:
        cache.set(cache_key, out, timeout=GEOCODE_CACHE_TTL)
    except Exception:
        pass
    return out


def get_weather_for_profile(profile):
    """
    Retrieves today's weather and 7-day upcoming forecast for the authenticated
    farmer's saved UserProfile location.
    """
    if not profile:
        return {
            'ok': False,
            'code': 'missing_location',
            'error': 'Your profile location is missing. Please update your Profile.',
        }

    village = clean_text(getattr(profile, 'village', ''))
    district = clean_text(getattr(profile, 'district', ''))
    state = clean_text(getattr(profile, 'state', ''))

    if not village or not district or not state:
        return {
            'ok': False,
            'code': 'missing_location',
            'error': 'Please complete your Village, District, and State in Profile to view weather.',
        }

    loc_hash = hashlib.sha256(
        f'{village.lower()}|{district.lower()}|{state.lower()}'.encode('utf-8')
    ).hexdigest()
    weather_cache_key = f'agro_weather_v1:{loc_hash}'

    try:
        cached_weather = cache.get(weather_cache_key)
        if isinstance(cached_weather, dict) and cached_weather.get('ok'):
            return {**cached_weather, 'cached': True}
    except Exception:
        pass

    try:
        geo = geocode_village(village, district, state)
        if not geo.get('ok'):
            return geo

        params = urllib.parse.urlencode({
            'latitude': geo['latitude'],
            'longitude': geo['longitude'],
            'current': 'temperature_2m,relative_humidity_2m,weather_code,wind_speed_10m',
            'daily': 'weather_code,temperature_2m_max,temperature_2m_min,precipitation_sum,precipitation_probability_max',
            'timezone': 'auto',
            'forecast_days': 8,
        })
        raw = _fetch_json(f'{FORECAST_URL}?{params}')
    except (TimeoutError, socket.timeout):
        return {'ok': False, 'code': 'timeout', 'error': 'Weather service timed out. Please try again.'}
    except urllib.error.HTTPError as exc:
        if exc.code == 429:
            return {'ok': False, 'code': 'rate_limit', 'error': 'Weather service is busy. Please try again shortly.'}
        return {'ok': False, 'code': 'api_error', 'error': 'Weather service is currently unavailable.'}
    except urllib.error.URLError:
        return {'ok': False, 'code': 'network_error', 'error': 'Could not reach the weather service.'}
    except Exception:
        return {'ok': False, 'code': 'api_error', 'error': 'Unable to load weather data right now.'}

    current = raw.get('current') or {}
    daily = raw.get('daily') or {}
    dates = daily.get('time') or []

    if not dates or current.get('temperature_2m') is None:
        return {'ok': False, 'code': 'invalid_response', 'error': 'Incomplete weather data received.'}

    min_temps = daily.get('temperature_2m_min') or []
    max_temps = daily.get('temperature_2m_max') or []
    codes = daily.get('weather_code') or []
    rain_probs = daily.get('precipitation_probability_max') or []
    rain_sums = daily.get('precipitation_sum') or []

    forecast = []
    for idx, date_str in enumerate(dates[:8]):
        try:
            dt = datetime.strptime(date_str, '%Y-%m-%d')
            day_name = 'Today' if idx == 0 else ('Tomorrow' if idx == 1 else dt.strftime('%A'))
        except ValueError:
            day_name = f'Day {idx + 1}'

        code_val = codes[idx] if idx < len(codes) else None
        cond_text, icon_key = map_weather_code(code_val)

        forecast.append({
            'date': date_str,
            'dayName': day_name,
            'condition': cond_text,
            'icon': icon_key,
            'minTempC': min_temps[idx] if idx < len(min_temps) else None,
            'maxTempC': max_temps[idx] if idx < len(max_temps) else None,
            'rainProbability': rain_probs[idx] if idx < len(rain_probs) else None,
            'rainfallMm': rain_sums[idx] if idx < len(rain_sums) else None,
        })

    curr_cond, curr_icon = map_weather_code(current.get('weather_code'))
    today_daily = forecast[0] if forecast else {}

    result = {
        'ok': True,
        'location': {
            'village': village,
            'district': district,
            'state': state,
            'display': f'{village}, {district}, {state}',
        },
        'gridNote': 'Forecasts are based on the nearest supported forecast grid for your saved village.',
        'today': {
            'date': today_daily.get('date'),
            'currentTempC': current.get('temperature_2m'),
            'condition': curr_cond,
            'icon': curr_icon,
            'minTempC': today_daily.get('minTempC'),
            'maxTempC': today_daily.get('maxTempC'),
            'humidity': current.get('relative_humidity_2m'),
            'windSpeedKmh': current.get('wind_speed_10m'),
            'rainProbability': today_daily.get('rainProbability'),
            'rainfallMm': today_daily.get('rainfallMm'),
        },
        'forecast': forecast,
        'cached': False,
    }

    try:
        cache.set(weather_cache_key, result, timeout=WEATHER_CACHE_TTL)
    except Exception:
        pass

    return result
