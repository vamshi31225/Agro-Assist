from datetime import date
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
import hashlib
import json
import re
import socket
import urllib.error
import urllib.parse
import urllib.request

from django.core.cache import cache
from django.db.models import Max
from django.utils import timezone

from accounts.validators import clean_text
from .models import Crop, MandiPriceRecord

MANDI_API_URL = 'https://api.dharun.dev/v1/mandi'
MANDI_SOURCE_NAME = 'api.dharun.dev (Agmarknet via data.gov.in)'
MANDI_UNIT = '₹/quintal'
MANDI_UNIT_NOTE = '1 quintal = 100 kg'
API_TIMEOUT_SECONDS = 12
DEFAULT_CACHE_TTL_SECONDS = 30 * 60
PAGE_LIMIT = 200
MAX_PAGES = 5

# Safe trailing qualifier tokens allowed after a crop name (e.g. "Groundnut pods(raw)")
_ALLOWED_TRAILING_QUALIFIERS = {
    'pods',
    'pod',
    'seed',
    'seeds',
    'grain',
    'grains',
    'whole',
    'raw',
}


def normalize_location(value):
    return clean_text(value).lower()


def _parse_decimal_price(value):
    if value is None or isinstance(value, bool):
        return None
    try:
        dec = Decimal(str(value))
    except (InvalidOperation, ValueError, TypeError):
        return None
    if not dec.is_finite() or dec <= 0:
        return None
    return dec.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)


def _parse_price_date(value):
    raw = str(value or '').strip()
    if not raw:
        return None
    try:
        return date.fromisoformat(raw)
    except ValueError:
        return None


def _parse_max_age(cache_control_header):
    if not cache_control_header:
        return DEFAULT_CACHE_TTL_SECONDS
    match = re.search(r'max-age=(\d+)', str(cache_control_header), re.IGNORECASE)
    if not match:
        return DEFAULT_CACHE_TTL_SECONDS
    try:
        age = int(match.group(1))
    except ValueError:
        return DEFAULT_CACHE_TTL_SECONDS
    return max(60, min(age, DEFAULT_CACHE_TTL_SECONDS))


def _cache_key(state, district):
    norm = f'{normalize_location(state)}|{normalize_location(district)}'
    digest = hashlib.sha256(norm.encode('utf-8')).hexdigest()
    return f'agro_mandi_prices_v1:{digest}'


def matches_crop(crop_name, commodity_name):
    """
    Strictly matches an admin-configured crop name against an Agmarknet commodity name.
    Supports exact match, parenthetical qualification removal (e.g. "Paddy(Fine/Superfine/Grade A)"),
    exact parenthetical alias (e.g. "Ladies Finger" in "Bhindi(Ladies Finger)"),
    and explicit safe qualifier suffix (e.g. "Groundnut" -> "Groundnut pods(raw)").
    """
    crop_norm = clean_text(crop_name).lower()
    comm_norm = clean_text(commodity_name).lower()
    if not crop_norm or not comm_norm:
        return False

    if crop_norm == comm_norm:
        return True

    # Strip parenthetical parts: "Paddy(Fine/Superfine/Grade A)" -> "paddy"
    base_norm = clean_text(re.sub(r'\([^)]*\)', ' ', comm_norm)).lower()
    if crop_norm == base_norm:
        return True

    # Check exact match on parenthetical aliases: "Bhindi(Ladies Finger)" -> "ladies finger"
    for alias in re.findall(r'\(([^)]*)\)', comm_norm):
        alias_norm = clean_text(alias).lower()
        if alias_norm and crop_norm == alias_norm:
            return True

    # Allow only explicit safe qualifier tokens immediately after crop name
    if base_norm.startswith(crop_norm + ' '):
        remainder = base_norm[len(crop_norm):].strip()
        first_token = remainder.split(' ', 1)[0]
        if first_token in _ALLOWED_TRAILING_QUALIFIERS:
            return True

    return False


def _validate_and_normalize_record(raw, expected_state, expected_district, fetched_at):
    if not isinstance(raw, dict):
        return None

    state = clean_text(raw.get('state', ''))
    district = clean_text(raw.get('district', ''))
    market = clean_text(raw.get('market', ''))
    commodity = clean_text(raw.get('commodity', ''))
    variety = clean_text(raw.get('variety', ''))
    grade = clean_text(raw.get('grade', ''))

    if not state or not district or not market or not commodity:
        return None

    # Strictly enforce exact district and state match
    if normalize_location(state) != normalize_location(expected_state):
        return None
    if normalize_location(district) != normalize_location(expected_district):
        return None

    price_date = _parse_price_date(raw.get('date'))
    min_price = _parse_decimal_price(raw.get('min_price'))
    max_price = _parse_decimal_price(raw.get('max_price'))
    modal_price = _parse_decimal_price(raw.get('modal_price'))

    if not price_date or min_price is None or max_price is None or modal_price is None:
        return None
    if min_price > max_price:
        return None

    return {
        'state': state,
        'district': district,
        'market': market,
        'commodity': commodity,
        'variety': variety,
        'grade': grade,
        'min_price': min_price,
        'max_price': max_price,
        'modal_price': modal_price,
        'unit': MANDI_UNIT,
        'price_date': price_date,
        'source': MANDI_SOURCE_NAME,
        'fetched_at': fetched_at,
    }


def _serialize_record_dict(rec, cached=False):
    return {
        'market': rec['market'],
        'commodity': rec['commodity'],
        'variety': rec.get('variety', ''),
        'grade': rec.get('grade', ''),
        'minPrice': float(rec['min_price']),
        'maxPrice': float(rec['max_price']),
        'modalPrice': float(rec['modal_price']),
        'unit': rec.get('unit', MANDI_UNIT),
        'priceDate': rec['price_date'].isoformat() if hasattr(rec['price_date'], 'isoformat') else str(rec['price_date']),
        'source': rec.get('source', MANDI_SOURCE_NAME),
        'fetchedAt': rec['fetched_at'].isoformat() if hasattr(rec['fetched_at'], 'isoformat') else str(rec['fetched_at']),
        'cached': cached,
    }


def _serialize_model_record(obj, cached=True):
    return {
        'market': obj.market,
        'commodity': obj.commodity,
        'variety': obj.variety,
        'grade': obj.grade,
        'minPrice': float(obj.min_price),
        'maxPrice': float(obj.max_price),
        'modalPrice': float(obj.modal_price),
        'unit': obj.unit,
        'priceDate': obj.price_date.isoformat(),
        'source': obj.source,
        'fetchedAt': obj.fetched_at.isoformat(),
        'cached': cached,
    }


def _fetch_api_page(state, district, offset=0):
    params = urllib.parse.urlencode({
        'state': state,
        'district': district,
        'limit': PAGE_LIMIT,
        'offset': offset,
    })
    url = f'{MANDI_API_URL}?{params}'
    req = urllib.request.Request(
        url,
        headers={'Accept': 'application/json', 'User-Agent': 'AgroAssist/1.0'},
        method='GET',
    )
    with urllib.request.urlopen(req, timeout=API_TIMEOUT_SECONDS) as resp:
        raw_body = resp.read().decode('utf-8')
        cache_control = resp.headers.get('Cache-Control', '') if resp.headers else ''
        payload = json.loads(raw_body)
        if not isinstance(payload, dict) or not isinstance(payload.get('data'), list):
            raise ValueError('Invalid API response format.')
        return payload, cache_control


def _persist_records(validated_records):
    for rec in validated_records:
        existing = MandiPriceRecord.objects.filter(
            state__iexact=rec['state'],
            district__iexact=rec['district'],
            market__iexact=rec['market'],
            commodity__iexact=rec['commodity'],
            variety__iexact=rec['variety'],
            grade__iexact=rec['grade'],
            price_date=rec['price_date'],
        ).first()

        if existing:
            existing.min_price = rec['min_price']
            existing.max_price = rec['max_price']
            existing.modal_price = rec['modal_price']
            existing.unit = rec['unit']
            existing.source = rec['source']
            existing.fetched_at = rec['fetched_at']
            existing.save(update_fields=[
                'min_price',
                'max_price',
                'modal_price',
                'unit',
                'source',
                'fetched_at',
            ])
        else:
            MandiPriceRecord.objects.create(**rec)


def _load_db_fallback(state, district):
    qs = MandiPriceRecord.objects.filter(
        state__iexact=state,
        district__iexact=district,
    )
    latest_date = qs.aggregate(latest=Max('price_date'))['latest']
    if not latest_date:
        return [], None, None
    records = list(qs.filter(price_date=latest_date).order_by('commodity', 'market', 'id'))
    serialized = [_serialize_model_record(obj, cached=True) for obj in records]
    latest_fetched = max((obj.fetched_at for obj in records), default=None)
    return serialized, latest_date.isoformat(), latest_fetched.isoformat() if latest_fetched else None


def _build_crop_payload(active_crops, records, district, state):
    crop_entries = []
    any_crop_data = False

    for crop in active_crops:
        matched = [
            rec for rec in records
            if matches_crop(crop.name, rec.get('commodity', ''))
        ]
        if matched:
            any_crop_data = True
            crop_entries.append({
                'cropId': crop.id,
                'cropName': crop.name,
                'available': True,
                'message': None,
                'records': matched,
            })
        else:
            crop_entries.append({
                'cropId': crop.id,
                'cropName': crop.name,
                'available': False,
                'message': 'Price currently unavailable for this crop.',
                'records': [],
            })

    if not active_crops:
        overall_message = 'No crops are currently configured. Please check back later.'
    elif not records:
        overall_message = f'No mandi price records are currently available for {district}, {state}.'
    elif not any_crop_data:
        overall_message = f'No matching mandi prices were found for your configured crops in {district}, {state}.'
    else:
        overall_message = None

    return crop_entries, bool(records and any_crop_data), overall_message


def get_mandi_prices_for_profile(profile):
    """
    Returns live or cached mandi prices strictly filtered to the authenticated farmer's
    saved district and state, matched against admin-configured active crops.
    """
    if profile is None:
        return {
            'ok': False,
            'code': 'missing_location',
            'status_code': 400,
            'error': 'Please complete your profile with your district and state to view mandi prices.',
        }

    village = clean_text(getattr(profile, 'village', ''))
    district = clean_text(getattr(profile, 'district', ''))
    state = clean_text(getattr(profile, 'state', ''))

    if not district or not state:
        return {
            'ok': False,
            'code': 'missing_location',
            'status_code': 400,
            'error': 'Please update your profile with both district and state to view mandi prices.',
        }

    active_crops = list(Crop.objects.filter(is_active=True).order_by('name', 'id'))
    location_info = {
        'village': village,
        'district': district,
        'state': state,
    }

    if not active_crops:
        return {
            'ok': True,
            'location': location_info,
            'unit': MANDI_UNIT,
            'unitNote': MANDI_UNIT_NOTE,
            'source': MANDI_SOURCE_NAME,
            'cached': False,
            'staleFallback': False,
            'fetchedAt': None,
            'latestPriceDate': None,
            'hasData': False,
            'message': 'No crops are currently configured. Please check back later.',
            'notice': None,
            'crops': [],
        }

    key = _cache_key(state, district)
    cached_bundle = None
    try:
        cached_bundle = cache.get(key)
    except Exception:
        cached_bundle = None

    if isinstance(cached_bundle, dict) and isinstance(cached_bundle.get('records'), list):
        records = [
            {**rec, 'cached': True}
            for rec in cached_bundle['records']
        ]
        crop_entries, has_data, message = _build_crop_payload(active_crops, records, district, state)
        return {
            'ok': True,
            'location': location_info,
            'unit': MANDI_UNIT,
            'unitNote': MANDI_UNIT_NOTE,
            'source': MANDI_SOURCE_NAME,
            'cached': True,
            'staleFallback': False,
            'fetchedAt': cached_bundle.get('fetchedAt'),
            'latestPriceDate': cached_bundle.get('latestPriceDate'),
            'hasData': has_data,
            'message': message,
            'notice': None,
            'crops': crop_entries,
        }

    # Fetch fresh data from upstream API
    fetched_at = timezone.now()
    raw_records = []
    cache_ttl = DEFAULT_CACHE_TTL_SECONDS
    error_code = None
    error_status = 503
    error_message = 'Live mandi price service is temporarily unavailable. Please try again later.'

    try:
        offset = 0
        for _ in range(MAX_PAGES):
            payload, cache_control = _fetch_api_page(state, district, offset=offset)
            if offset == 0:
                cache_ttl = _parse_max_age(cache_control)
            page_data = payload.get('data') or []
            raw_records.extend(page_data)
            meta = payload.get('meta') or {}
            total = meta.get('total')
            if not page_data or len(page_data) < PAGE_LIMIT:
                break
            if isinstance(total, int) and len(raw_records) >= total:
                break
            offset += PAGE_LIMIT
    except urllib.error.HTTPError as exc:
        if exc.code == 429:
            error_code = 'rate_limited'
            error_status = 429
            error_message = 'Mandi price service is busy right now. Please try again in a minute.'
        else:
            error_code = 'upstream_error'
            error_status = 503
            error_message = 'Live mandi price service is temporarily unavailable. Please try again later.'
    except (urllib.error.URLError, TimeoutError, socket.timeout):
        error_code = 'upstream_timeout'
        error_status = 503
        error_message = 'Could not reach the live mandi price service. Please try again later.'
    except (ValueError, json.JSONDecodeError):
        error_code = 'invalid_response'
        error_status = 503
        error_message = 'Received invalid data from the live mandi price service. Please try again later.'

    if error_code is not None:
        fallback_records, fallback_date, fallback_fetched = _load_db_fallback(state, district)
        if fallback_records:
            crop_entries, has_data, message = _build_crop_payload(
                active_crops, fallback_records, district, state
            )
            return {
                'ok': True,
                'location': location_info,
                'unit': MANDI_UNIT,
                'unitNote': MANDI_UNIT_NOTE,
                'source': MANDI_SOURCE_NAME,
                'cached': True,
                'staleFallback': True,
                'fetchedAt': fallback_fetched,
                'latestPriceDate': fallback_date,
                'hasData': has_data,
                'message': message,
                'notice': (
                    f'Live mandi service is temporarily unavailable. '
                    f'Showing previously saved prices from {fallback_date}.'
                ),
                'crops': crop_entries,
            }
        return {
            'ok': False,
            'code': error_code,
            'status_code': error_status,
            'error': error_message,
        }

    # Validate & strictly filter records by (state, district)
    validated_records = []
    for raw in raw_records:
        cleaned = _validate_and_normalize_record(raw, state, district, fetched_at)
        if cleaned is not None:
            validated_records.append(cleaned)

    if validated_records:
        _persist_records(validated_records)

    serialized_records = [
        _serialize_record_dict(rec, cached=False)
        for rec in validated_records
    ]
    latest_price_date = max(
        (rec['price_date'].isoformat() for rec in validated_records),
        default=None,
    )
    fetched_iso = fetched_at.isoformat()

    try:
        cache.set(
            key,
            {
                'records': serialized_records,
                'fetchedAt': fetched_iso,
                'latestPriceDate': latest_price_date,
            },
            timeout=cache_ttl,
        )
    except Exception:
        pass

    crop_entries, has_data, message = _build_crop_payload(
        active_crops, serialized_records, district, state
    )
    return {
        'ok': True,
        'location': location_info,
        'unit': MANDI_UNIT,
        'unitNote': MANDI_UNIT_NOTE,
        'source': MANDI_SOURCE_NAME,
        'cached': False,
        'staleFallback': False,
        'fetchedAt': fetched_iso,
        'latestPriceDate': latest_price_date,
        'hasData': has_data,
        'message': message,
        'notice': None,
        'crops': crop_entries,
    }
