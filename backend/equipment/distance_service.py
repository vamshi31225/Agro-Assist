import hashlib
import json
import math
import socket
import urllib.error
import urllib.request
from django.conf import settings
from django.core.cache import cache

from accounts.validators import clean_text

ALLOWED_CONFIDENCE = {'high', 'medium', 'low'}
ALLOWED_MATCH_STATUS = {'matched', 'ambiguous', 'not_found'}
MAX_REASONABLE_DISTANCE_KM = 3500.0
CACHE_TTL_SECONDS = 24 * 60 * 60
AI_ESTIMATE_DISCLAIMER = (
    'This is an AI-estimated approximate distance, not a verified road distance.'
)


def _extract_location_dict(location_or_profile):
    """Extracts village, mandal, district, and state from a UserProfile or dict."""
    if isinstance(location_or_profile, dict):
        raw = location_or_profile
    else:
        raw = {
            'village': getattr(location_or_profile, 'village', ''),
            'mandal': getattr(location_or_profile, 'mandal', ''),
            'district': getattr(location_or_profile, 'district', ''),
            'state': getattr(location_or_profile, 'state', ''),
        }

    return {
        'village': clean_text(raw.get('village', '')),
        'mandal': clean_text(raw.get('mandal', '')),
        'district': clean_text(raw.get('district', '')),
        'state': clean_text(raw.get('state', '')),
    }


def _validate_location_fields(loc, label):
    missing = [field for field in ('village', 'mandal', 'district', 'state') if not loc.get(field)]
    if missing:
        return f"{label} is missing required location fields: {', '.join(missing)}."
    return None


def _build_cache_key(farmer_loc, owner_loc):
    def _norm(loc):
        return '|'.join(
            [
                loc['village'].lower(),
                loc['mandal'].lower(),
                loc['district'].lower(),
                loc['state'].lower(),
            ]
        )

    raw_pair = f"{_norm(farmer_loc)}<->{_norm(owner_loc)}"
    digest = hashlib.sha256(raw_pair.encode('utf-8')).hexdigest()
    return f'agro_distance_v1:{digest}'


def _build_gemini_payload(farmer_loc, owner_loc):
    prompt = (
        'Estimate the approximate distance in kilometers between these two Indian rural locations.\n'
        f"Location A: Village {farmer_loc['village']}, Mandal {farmer_loc['mandal']}, "
        f"District {farmer_loc['district']}, State {farmer_loc['state']}, India.\n"
        f"Location B: Village {owner_loc['village']}, Mandal {owner_loc['mandal']}, "
        f"District {owner_loc['district']}, State {owner_loc['state']}, India.\n"
        'Return JSON only with approximate_distance_km, confidence (high, medium, or low), '
        'explanation, and location_match_status (matched, ambiguous, or not_found). '
        'If either location is ambiguous or cannot be identified, set location_match_status accordingly.'
    )

    return {
        'contents': [{'parts': [{'text': prompt}]}],
        'generationConfig': {
            'temperature': 0.1,
            'responseMimeType': 'application/json',
            'responseSchema': {
                'type': 'OBJECT',
                'properties': {
                    'approximate_distance_km': {'type': 'NUMBER'},
                    'confidence': {'type': 'STRING', 'enum': ['high', 'medium', 'low']},
                    'explanation': {'type': 'STRING'},
                    'location_match_status': {
                        'type': 'STRING',
                        'enum': ['matched', 'ambiguous', 'not_found'],
                    },
                },
                'required': [
                    'approximate_distance_km',
                    'confidence',
                    'explanation',
                    'location_match_status',
                ],
            },
        },
    }


def _call_gemini_api(api_key, model, payload, timeout_seconds):
    url = f'https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent'
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode('utf-8'),
        headers={
            'Content-Type': 'application/json',
            'x-goog-api-key': api_key,
        },
        method='POST',
    )
    with urllib.request.urlopen(req, timeout=timeout_seconds) as resp:
        return json.loads(resp.read().decode('utf-8'))


def _parse_and_validate_gemini_response(raw_api_response):
    try:
        candidates = raw_api_response.get('candidates') or []
        text = candidates[0]['content']['parts'][0]['text']
        parsed = json.loads(text)
    except (AttributeError, IndexError, KeyError, TypeError, json.JSONDecodeError):
        return {'ok': False, 'code': 'invalid_response', 'error': 'Invalid response format from Gemini API.'}

    if not isinstance(parsed, dict):
        return {'ok': False, 'code': 'invalid_response', 'error': 'Gemini response must be a JSON object.'}

    match_status = str(parsed.get('location_match_status', '')).strip().lower()
    if match_status not in ALLOWED_MATCH_STATUS:
        return {'ok': False, 'code': 'invalid_response', 'error': 'Invalid location_match_status from Gemini.'}
    if match_status == 'ambiguous':
        return {'ok': False, 'code': 'ambiguous_location', 'error': 'Location could not be uniquely matched (ambiguous).'}
    if match_status == 'not_found':
        return {'ok': False, 'code': 'location_not_found', 'error': 'One or both locations could not be found.'}

    confidence = str(parsed.get('confidence', '')).strip().lower()
    if confidence not in ALLOWED_CONFIDENCE:
        return {'ok': False, 'code': 'invalid_response', 'error': 'Invalid confidence level from Gemini.'}
    if confidence == 'low':
        return {'ok': False, 'code': 'low_confidence', 'error': 'Distance estimate confidence is too low.'}

    raw_dist = parsed.get('approximate_distance_km')
    if isinstance(raw_dist, bool) or not isinstance(raw_dist, (int, float)):
        return {'ok': False, 'code': 'invalid_distance', 'error': 'Distance must be a numeric value.'}

    distance = float(raw_dist)
    if not math.isfinite(distance) or distance < 0 or distance > MAX_REASONABLE_DISTANCE_KM:
        return {'ok': False, 'code': 'invalid_distance', 'error': 'Distance value is out of valid range.'}

    explanation = clean_text(parsed.get('explanation', ''))
    if not explanation:
        return {'ok': False, 'code': 'invalid_response', 'error': 'Missing explanation in Gemini response.'}

    return {
        'ok': True,
        'approximate_distance_km': round(distance, 2),
        'confidence': confidence,
        'explanation': explanation,
        'location_match_status': match_status,
        'is_ai_estimate': True,
        'disclaimer': AI_ESTIMATE_DISCLAIMER,
        'cached': False,
    }


def estimate_distance(farmer_location, owner_location):
    """
    Estimates approximate distance (km) between a farmer's location and an
    equipment owner's location using Gemini API, with validation and caching.
    """
    farmer_loc = _extract_location_dict(farmer_location)
    owner_loc = _extract_location_dict(owner_location)

    farmer_err = _validate_location_fields(farmer_loc, 'Farmer profile')
    if farmer_err:
        return {'ok': False, 'code': 'missing_location', 'error': farmer_err}

    owner_err = _validate_location_fields(owner_loc, 'Equipment Owner profile')
    if owner_err:
        return {'ok': False, 'code': 'missing_location', 'error': owner_err}

    cache_key = _build_cache_key(farmer_loc, owner_loc)
    try:
        cached_val = cache.get(cache_key)
        if isinstance(cached_val, dict) and cached_val.get('ok'):
            return {**cached_val, 'cached': True}
    except Exception:
        pass

    api_key = getattr(settings, 'GEMINI_API_KEY', '').strip()
    if not api_key:
        return {
            'ok': False,
            'code': 'missing_api_key',
            'error': 'GEMINI_API_KEY is not configured in the backend environment.',
        }

    model = getattr(settings, 'GEMINI_MODEL', 'gemini-3.1-flash-lite').strip() or 'gemini-3.1-flash-lite'
    timeout_seconds = int(getattr(settings, 'GEMINI_TIMEOUT_SECONDS', 15))
    payload = _build_gemini_payload(farmer_loc, owner_loc)

    try:
        raw_response = _call_gemini_api(api_key, model, payload, timeout_seconds)
    except (TimeoutError, socket.timeout):
        return {'ok': False, 'code': 'timeout', 'error': 'Gemini API request timed out.'}
    except urllib.error.HTTPError as exc:
        return {
            'ok': False,
            'code': 'api_error',
            'error': f'Gemini API returned HTTP {exc.code}.',
        }
    except urllib.error.URLError:
        return {'ok': False, 'code': 'api_error', 'error': 'Failed to reach Gemini API.'}
    except Exception:
        return {'ok': False, 'code': 'api_error', 'error': 'Unexpected error calling Gemini API.'}

    result = _parse_and_validate_gemini_response(raw_response)
    if result.get('ok'):
        try:
            cache.set(cache_key, result, timeout=CACHE_TTL_SECONDS)
        except Exception:
            pass

    return result
