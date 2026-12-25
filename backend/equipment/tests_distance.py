import json
import socket
import urllib.error
from types import SimpleNamespace
from unittest.mock import patch

from django.core.cache import cache
from django.test import SimpleTestCase, override_settings

from equipment.distance_service import AI_ESTIMATE_DISCLAIMER, estimate_distance


def _gemini_payload(obj):
    return {
        'candidates': [
            {
                'content': {
                    'parts': [
                        {'text': json.dumps(obj) if not isinstance(obj, str) else obj}
                    ]
                }
            }
        ]
    }


@override_settings(GEMINI_API_KEY='test-dummy-key', GEMINI_MODEL='gemini-2.5-flash')
class GeminiDistanceServiceTests(SimpleTestCase):
    def setUp(self):
        cache.clear()
        self.farmer_profile = SimpleNamespace(
            village='Narsapur',
            mandal='Narsapur',
            district='Medak',
            state='Telangana',
        )
        self.owner_profile = SimpleNamespace(
            village='Siddipet',
            mandal='Siddipet Urban',
            district='Siddipet',
            state='Telangana',
        )

    @patch('equipment.distance_service._call_gemini_api')
    def test_valid_gemini_response(self, mock_call):
        mock_call.return_value = _gemini_payload({
            'approximate_distance_km': 42.5,
            'confidence': 'high',
            'explanation': 'Approximate distance between Narsapur and Siddipet.',
            'location_match_status': 'matched',
        })

        res = estimate_distance(self.farmer_profile, self.owner_profile)
        self.assertTrue(res['ok'])
        self.assertEqual(res['approximate_distance_km'], 42.5)
        self.assertEqual(res['confidence'], 'high')
        self.assertEqual(res['location_match_status'], 'matched')
        self.assertTrue(res['is_ai_estimate'])
        self.assertEqual(res['disclaimer'], AI_ESTIMATE_DISCLAIMER)
        self.assertFalse(res['cached'])
        mock_call.assert_called_once()

    @patch('equipment.distance_service._call_gemini_api')
    def test_ambiguous_location_rejected(self, mock_call):
        mock_call.return_value = _gemini_payload({
            'approximate_distance_km': 25,
            'confidence': 'medium',
            'explanation': 'Multiple villages match this name.',
            'location_match_status': 'ambiguous',
        })
        res = estimate_distance(self.farmer_profile, self.owner_profile)
        self.assertFalse(res['ok'])
        self.assertEqual(res['code'], 'ambiguous_location')
        self.assertNotIn('approximate_distance_km', res)

    @patch('equipment.distance_service._call_gemini_api')
    def test_location_not_found_rejected(self, mock_call):
        mock_call.return_value = _gemini_payload({
            'approximate_distance_km': 0,
            'confidence': 'high',
            'explanation': 'Village not found.',
            'location_match_status': 'not_found',
        })
        res = estimate_distance(self.farmer_profile, self.owner_profile)
        self.assertFalse(res['ok'])
        self.assertEqual(res['code'], 'location_not_found')

    @patch('equipment.distance_service._call_gemini_api')
    def test_missing_location_fields_rejected_without_api_call(self, mock_call):
        incomplete = {'village': 'Narsapur', 'mandal': '', 'district': 'Medak', 'state': 'Telangana'}
        res = estimate_distance(incomplete, self.owner_profile)
        self.assertFalse(res['ok'])
        self.assertEqual(res['code'], 'missing_location')
        mock_call.assert_not_called()

    @patch('equipment.distance_service._call_gemini_api')
    def test_invalid_json_rejected(self, mock_call):
        mock_call.return_value = _gemini_payload('not valid json {{{')
        res = estimate_distance(self.farmer_profile, self.owner_profile)
        self.assertFalse(res['ok'])
        self.assertEqual(res['code'], 'invalid_response')

    @patch('equipment.distance_service._call_gemini_api')
    def test_negative_distance_rejected(self, mock_call):
        mock_call.return_value = _gemini_payload({
            'approximate_distance_km': -5,
            'confidence': 'high',
            'explanation': 'Negative distance.',
            'location_match_status': 'matched',
        })
        res = estimate_distance(self.farmer_profile, self.owner_profile)
        self.assertFalse(res['ok'])
        self.assertEqual(res['code'], 'invalid_distance')

    @patch('equipment.distance_service._call_gemini_api')
    def test_non_numeric_or_infinite_distance_rejected(self, mock_call):
        for bad_val in ['forty-two', True, 99999]:
            mock_call.return_value = _gemini_payload({
                'approximate_distance_km': bad_val,
                'confidence': 'high',
                'explanation': 'Bad distance.',
                'location_match_status': 'matched',
            })
            res = estimate_distance(self.farmer_profile, self.owner_profile)
            self.assertFalse(res['ok'])
            self.assertEqual(res['code'], 'invalid_distance')

        # Raw JSON containing NaN/Infinity fails strict JSON parsing or finiteness
        mock_call.return_value = {
            'candidates': [{'content': {'parts': [{'text': '{"approximate_distance_km": Infinity, "confidence": "high", "explanation": "inf", "location_match_status": "matched"}'}]}}]
        }
        res_inf = estimate_distance(self.farmer_profile, self.owner_profile)
        self.assertFalse(res_inf['ok'])
        self.assertEqual(res_inf['code'], 'invalid_distance')

    @patch('equipment.distance_service._call_gemini_api')
    def test_low_confidence_rejected(self, mock_call):
        mock_call.return_value = _gemini_payload({
            'approximate_distance_km': 30,
            'confidence': 'low',
            'explanation': 'Uncertain location.',
            'location_match_status': 'matched',
        })
        res = estimate_distance(self.farmer_profile, self.owner_profile)
        self.assertFalse(res['ok'])
        self.assertEqual(res['code'], 'low_confidence')

    @patch('equipment.distance_service._call_gemini_api')
    def test_api_timeout_and_failure_handled(self, mock_call):
        mock_call.side_effect = socket.timeout('timed out')
        res_timeout = estimate_distance(self.farmer_profile, self.owner_profile)
        self.assertFalse(res_timeout['ok'])
        self.assertEqual(res_timeout['code'], 'timeout')

        mock_call.side_effect = urllib.error.URLError('network down')
        res_err = estimate_distance(self.farmer_profile, self.owner_profile)
        self.assertFalse(res_err['ok'])
        self.assertEqual(res_err['code'], 'api_error')

    @override_settings(GEMINI_API_KEY='')
    @patch('equipment.distance_service._call_gemini_api')
    def test_missing_api_key_rejected_without_call(self, mock_call):
        res = estimate_distance(self.farmer_profile, self.owner_profile)
        self.assertFalse(res['ok'])
        self.assertEqual(res['code'], 'missing_api_key')
        mock_call.assert_not_called()

    @patch('equipment.distance_service._call_gemini_api')
    def test_cache_reuse_and_separate_cache_entries(self, mock_call):
        mock_call.return_value = _gemini_payload({
            'approximate_distance_km': 42.0,
            'confidence': 'high',
            'explanation': 'Estimated distance.',
            'location_match_status': 'matched',
        })

        # First call hits API
        first = estimate_distance(self.farmer_profile, self.owner_profile)
        self.assertTrue(first['ok'])
        self.assertFalse(first['cached'])
        self.assertEqual(mock_call.call_count, 1)

        # Second call with different casing/whitespace hits cache without API call
        normalized_farmer = {
            'village': '  narsapur ',
            'mandal': 'NARSAPUR',
            'district': 'medak',
            'state': 'telangana',
        }
        second = estimate_distance(normalized_farmer, self.owner_profile)
        self.assertTrue(second['ok'])
        self.assertTrue(second['cached'])
        self.assertEqual(second['approximate_distance_km'], 42.0)
        self.assertEqual(mock_call.call_count, 1)

        # Different location pair triggers a separate API call and cache entry
        other_owner = {
            'village': 'Gajwel',
            'mandal': 'Gajwel',
            'district': 'Siddipet',
            'state': 'Telangana',
        }
        mock_call.return_value = _gemini_payload({
            'approximate_distance_km': 28.0,
            'confidence': 'medium',
            'explanation': 'Estimated distance to Gajwel.',
            'location_match_status': 'matched',
        })
        third = estimate_distance(self.farmer_profile, other_owner)
        self.assertTrue(third['ok'])
        self.assertFalse(third['cached'])
        self.assertEqual(third['approximate_distance_km'], 28.0)
        self.assertEqual(mock_call.call_count, 2)
