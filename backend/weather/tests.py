import urllib.error
from unittest.mock import patch

from django.core.cache import cache
from rest_framework import status
from rest_framework.test import APITestCase

from accounts.models import AgroUser, Role, UserProfile


def _mock_geocode_kandagatla():
    return {
        'results': [
            {
                'name': 'Kandagatla',
                'admin1': 'Telangana',
                'admin2': 'Suryapet',
                'latitude': 17.26656,
                'longitude': 79.62886,
            }
        ]
    }


def _mock_geocode_narsapur():
    return {
        'results': [
            {
                'name': 'Narsāpur',
                'admin1': 'Telangana',
                'admin2': 'Nirmal',
                'latitude': 19.09368,
                'longitude': 78.15591,
            },
            {
                'name': 'Narsāpur',
                'admin1': 'Telangana',
                'admin2': 'Medak District',
                'latitude': 17.73736,
                'longitude': 78.28049,
            },
        ]
    }


def _mock_forecast(temp=28.5, code=0):
    dates = [
        '2026-12-25',
        '2026-12-26',
        '2026-12-27',
        '2026-12-28',
        '2026-12-29',
        '2026-12-30',
        '2026-12-31',
        '2027-01-01',
    ]
    return {
        'current': {
            'temperature_2m': temp,
            'relative_humidity_2m': 48,
            'weather_code': code,
            'wind_speed_10m': 11.2,
        },
        'daily': {
            'time': dates,
            'weather_code': [0, 61, 2, 3, 95, 0, 1, 51],
            'temperature_2m_min': [18.0, 19.0, 18.5, 17.5, 18.0, 19.0, 18.0, 17.0],
            'temperature_2m_max': [29.0, 27.0, 28.0, 26.5, 25.0, 29.5, 30.0, 28.0],
            'precipitation_probability_max': [5, 80, 20, 30, 90, 0, 10, 45],
            'precipitation_sum': [0.0, 12.4, 0.0, 0.2, 18.5, 0.0, 0.0, 2.1],
        },
    }


class WeatherAPITests(APITestCase):
    @classmethod
    def setUpTestData(cls):
        cls.farmer1 = AgroUser.objects.create_user(
            full_name='Kandagatla Farmer',
            password='FarmerPass1',
            role=Role.FARMER,
        )
        UserProfile.objects.create(
            user=cls.farmer1,
            mobile_number='9876530001',
            village='Kandagatla',
            mandal='Mothey',
            district='Suryapet',
            state='Telangana',
        )

        cls.farmer2 = AgroUser.objects.create_user(
            full_name='Medak Farmer',
            password='FarmerPass2',
            role=Role.FARMER,
        )
        UserProfile.objects.create(
            user=cls.farmer2,
            mobile_number='9876530002',
            village='Narsapur',
            mandal='Narsapur',
            district='Medak',
            state='Telangana',
        )

        cls.incomplete_farmer = AgroUser.objects.create_user(
            full_name='Incomplete Weather Farmer',
            password='FarmerPass3',
            role=Role.FARMER,
        )
        UserProfile.objects.create(
            user=cls.incomplete_farmer,
            mobile_number='9876530003',
            village='Kandagatla',
            mandal='',
            district='Suryapet',
            state='',
        )

    def setUp(self):
        cache.clear()

    def _login(self, username, password):
        res = self.client.post(
            '/api/auth/login',
            {'username': username, 'password': password},
            format='json',
        )
        self.assertEqual(res.status_code, status.HTTP_200_OK)

    def test_unauthenticated_rejected(self):
        self.assertEqual(self.client.get('/api/weather/').status_code, status.HTTP_401_UNAUTHORIZED)

    @patch('weather.services._fetch_json')
    def test_farmer_weather_and_7_day_forecast_and_cache(self, mock_fetch):
        def side_effect(url, timeout=12):
            if 'geocoding-api' in url:
                return _mock_geocode_kandagatla()
            return _mock_forecast(temp=28.5, code=0)

        mock_fetch.side_effect = side_effect
        self._login('Kandagatla Farmer', 'FarmerPass1')

        # Query params attempting to spoof another location are ignored
        res = self.client.get('/api/weather/?village=Delhi&district=Delhi&state=Delhi')
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(res.data['location']['display'], 'Kandagatla, Suryapet, Telangana')
        self.assertEqual(res.data['today']['currentTempC'], 28.5)
        self.assertEqual(res.data['today']['condition'], 'Sunny')
        self.assertEqual(res.data['today']['humidity'], 48)
        self.assertEqual(res.data['today']['windSpeedKmh'], 11.2)
        self.assertEqual(len(res.data['forecast']), 8)
        self.assertEqual(res.data['forecast'][0]['dayName'], 'Today')
        self.assertEqual(res.data['forecast'][1]['dayName'], 'Tomorrow')
        self.assertEqual(res.data['forecast'][1]['condition'], 'Rainy')
        self.assertEqual(res.data['forecast'][1]['rainProbability'], 80)
        self.assertEqual(res.data['forecast'][1]['rainfallMm'], 12.4)
        self.assertFalse(res.data['cached'])

        # Second call uses cache without calling Open-Meteo again
        calls_before = mock_fetch.call_count
        res2 = self.client.get('/api/weather/')
        self.assertEqual(res2.status_code, status.HTTP_200_OK)
        self.assertTrue(res2.data['cached'])
        self.assertEqual(mock_fetch.call_count, calls_before)

    @patch('weather.services._fetch_json')
    def test_district_matching_and_updated_profile_location(self, mock_fetch):
        called_urls = []

        def side_effect(url, timeout=12):
            called_urls.append(url)
            if 'geocoding-api' in url:
                if 'Kandagatla' in url:
                    return _mock_geocode_kandagatla()
                return _mock_geocode_narsapur()
            return _mock_forecast(temp=26.0, code=61)

        mock_fetch.side_effect = side_effect
        self._login('Medak Farmer', 'FarmerPass2')

        res = self.client.get('/api/weather/')
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(res.data['location']['display'], 'Narsapur, Medak, Telangana')
        # Selected Medak District (17.73736), NOT Nirmal (19.09368)
        forecast_url = [u for u in called_urls if 'api.open-meteo.com' in u][-1]
        self.assertIn('17.73736', forecast_url)

        # Farmer updates saved location -> weather respects updated location
        upd = self.client.patch(
            '/api/auth/me',
            {'village': 'Kandagatla', 'district': 'Suryapet', 'state': 'Telangana'},
            format='json',
        )
        self.assertEqual(upd.status_code, status.HTTP_200_OK)

        res_updated = self.client.get('/api/weather/')
        self.assertEqual(res_updated.status_code, status.HTTP_200_OK)
        self.assertEqual(res_updated.data['location']['display'], 'Kandagatla, Suryapet, Telangana')

    @patch('weather.services._fetch_json')
    def test_unknown_village_and_missing_location_and_network_error(self, mock_fetch):
        # Missing state in profile
        self._login('Incomplete Weather Farmer', 'FarmerPass3')
        missing_res = self.client.get('/api/weather/')
        self.assertEqual(missing_res.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(missing_res.data['code'], 'missing_location')
        mock_fetch.assert_not_called()

        # Unknown / mismatched village
        self.client.post('/api/auth/logout')
        self._login('Kandagatla Farmer', 'FarmerPass1')
        mock_fetch.return_value = {'results': []}
        not_found = self.client.get('/api/weather/')
        self.assertEqual(not_found.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(not_found.data['code'], 'location_not_found')

        # Network error
        cache.clear()
        mock_fetch.side_effect = urllib.error.URLError('network down')
        net_err = self.client.get('/api/weather/')
        self.assertEqual(net_err.status_code, status.HTTP_503_SERVICE_UNAVAILABLE)
        self.assertEqual(net_err.data['code'], 'network_error')
