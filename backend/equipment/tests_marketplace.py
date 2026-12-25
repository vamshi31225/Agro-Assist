import json
from unittest.mock import patch

from django.core.cache import cache
from django.test import override_settings
from rest_framework import status
from rest_framework.test import APITestCase

from accounts.models import AgroUser, Role, UserProfile
from equipment.models import AvailabilityStatus, Equipment, EquipmentCategory


def _gemini_ok(distance_km):
    return {
        'candidates': [
            {
                'content': {
                    'parts': [
                        {
                            'text': json.dumps({
                                'approximate_distance_km': distance_km,
                                'confidence': 'high',
                                'explanation': f'Approx {distance_km} km.',
                                'location_match_status': 'matched',
                            })
                        }
                    ]
                }
            }
        ]
    }


def _gemini_ambiguous():
    return {
        'candidates': [
            {
                'content': {
                    'parts': [
                        {
                            'text': json.dumps({
                                'approximate_distance_km': 10,
                                'confidence': 'medium',
                                'explanation': 'Ambiguous location.',
                                'location_match_status': 'ambiguous',
                            })
                        }
                    ]
                }
            }
        ]
    }


@override_settings(GEMINI_API_KEY='test-dummy-key', GEMINI_MODEL='gemini-3.1-flash-lite')
class FarmerMarketplaceAPITests(APITestCase):
    @classmethod
    def setUpTestData(cls):
        cls.farmer = AgroUser.objects.create_user(
            full_name='Ramesh Farmer',
            password='FarmerPass1',
            role=Role.FARMER,
        )
        UserProfile.objects.create(
            user=cls.farmer,
            mobile_number='9876511111',
            village='Narsapur',
            mandal='Narsapur',
            district='Medak',
            state='Telangana',
        )

        cls.incomplete_farmer = AgroUser.objects.create_user(
            full_name='Incomplete Farmer',
            password='FarmerPass2',
            role=Role.FARMER,
        )
        UserProfile.objects.create(
            user=cls.incomplete_farmer,
            mobile_number='9876511112',
            village='Narsapur',
            mandal='',
            district='Medak',
            state='',
        )

        # Owner 1: near (e.g. 25 km)
        cls.owner_near = AgroUser.objects.create_user(
            full_name='Near Owner',
            password='OwnerPass1',
            role=Role.EQUIPMENT_OWNER,
        )
        UserProfile.objects.create(
            user=cls.owner_near,
            mobile_number='9876501001',
            village='Toopran',
            mandal='Toopran',
            district='Medak',
            state='Telangana',
        )

        # Owner 2: boundary 50 km
        cls.owner_50km = AgroUser.objects.create_user(
            full_name='Boundary Owner',
            password='OwnerPass2',
            role=Role.EQUIPMENT_OWNER,
        )
        UserProfile.objects.create(
            user=cls.owner_50km,
            mobile_number='9876501002',
            village='Siddipet',
            mandal='Siddipet Urban',
            district='Siddipet',
            state='Telangana',
        )

        # Owner 3: far (> 50 km)
        cls.owner_far = AgroUser.objects.create_user(
            full_name='Far Owner',
            password='OwnerPass3',
            role=Role.EQUIPMENT_OWNER,
        )
        UserProfile.objects.create(
            user=cls.owner_far,
            mobile_number='9876501003',
            village='Adilabad',
            mandal='Adilabad',
            district='Adilabad',
            state='Telangana',
        )

        # Owner 4: missing mandal/state
        cls.owner_incomplete = AgroUser.objects.create_user(
            full_name='Incomplete Owner',
            password='OwnerPass4',
            role=Role.EQUIPMENT_OWNER,
        )
        UserProfile.objects.create(
            user=cls.owner_incomplete,
            mobile_number='9876501004',
            village='Gajwel',
            mandal='',
            district='Siddipet',
            state='',
        )

        # Owner 5: ambiguous location
        cls.owner_ambiguous = AgroUser.objects.create_user(
            full_name='Ambiguous Owner',
            password='OwnerPass5',
            role=Role.EQUIPMENT_OWNER,
        )
        UserProfile.objects.create(
            user=cls.owner_ambiguous,
            mobile_number='9876501005',
            village='Rampur',
            mandal='Rampur',
            district='Unknown',
            state='Telangana',
        )

        cls.staff_user = AgroUser.objects.create_user(
            full_name='Agro Staff',
            password='Staff@1234',
            role=Role.STAFF,
            is_staff=True,
        )
        UserProfile.objects.create(
            user=cls.staff_user,
            mobile_number='9000000002',
            village='Field Office',
            mandal='Hanamkonda',
            district='Warangal',
            state='Telangana',
        )

        cls.admin_user = AgroUser.objects.create_superuser(
            full_name='Agro Admin',
            password='Admin@1234',
        )
        UserProfile.objects.create(
            user=cls.admin_user,
            mobile_number='9000000001',
            village='Head Office',
            mandal='Khairatabad',
            district='Hyderabad',
            state='Telangana',
        )

        # Equipment items
        cls.eq_near = Equipment.objects.create(
            name='Near Tractor',
            category=EquipmentCategory.TRACTOR,
            hourly_price='600.00',
            owner=cls.owner_near,
            availability_status=AvailabilityStatus.AVAILABLE,
        )
        cls.eq_50km = Equipment.objects.create(
            name='Boundary Harvester',
            category=EquipmentCategory.HARVESTER,
            hourly_price='1200.00',
            owner=cls.owner_50km,
            availability_status=AvailabilityStatus.AVAILABLE,
        )
        cls.eq_unavailable = Equipment.objects.create(
            name='Unavailable Plough',
            category=EquipmentCategory.PLOUGH,
            hourly_price='300.00',
            owner=cls.owner_near,
            availability_status=AvailabilityStatus.UNAVAILABLE,
        )
        cls.eq_far = Equipment.objects.create(
            name='Far Sprayer',
            category=EquipmentCategory.SPRAYER,
            hourly_price='250.00',
            owner=cls.owner_far,
            availability_status=AvailabilityStatus.AVAILABLE,
        )
        cls.eq_incomplete = Equipment.objects.create(
            name='Incomplete Location Seeder',
            category=EquipmentCategory.SEEDER,
            hourly_price='400.00',
            owner=cls.owner_incomplete,
            availability_status=AvailabilityStatus.AVAILABLE,
        )
        cls.eq_ambiguous = Equipment.objects.create(
            name='Ambiguous Thresher',
            category=EquipmentCategory.THRESHER,
            hourly_price='500.00',
            owner=cls.owner_ambiguous,
            availability_status=AvailabilityStatus.AVAILABLE,
        )
        cls.eq_farmer_own = Equipment.objects.create(
            name='Farmer Own Rotavator',
            category=EquipmentCategory.ROTAVATOR,
            hourly_price='450.00',
            owner=cls.farmer,
            availability_status=AvailabilityStatus.AVAILABLE,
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

    def test_unauthenticated_and_non_farmer_rejected(self):
        self.assertEqual(
            self.client.get('/api/equipment/marketplace/').status_code,
            status.HTTP_401_UNAUTHORIZED,
        )

        for username, pw in [
            ('Near Owner', 'OwnerPass1'),
            ('Agro Staff', 'Staff@1234'),
            ('Agro Admin', 'Admin@1234'),
        ]:
            self.client.post('/api/auth/logout')
            self._login(username, pw)
            self.assertEqual(
                self.client.get('/api/equipment/marketplace/').status_code,
                status.HTTP_403_FORBIDDEN,
            )

    def test_missing_farmer_location_handled_safely(self):
        self._login('Incomplete Farmer', 'FarmerPass2')
        res = self.client.get('/api/equipment/marketplace/')
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(res.data['code'], 'missing_farmer_location')

    @patch('equipment.distance_service._call_gemini_api')
    def test_marketplace_filtering_privacy_and_cache_reuse(self, mock_call):
        def side_effect(api_key, model, payload, timeout):
            text = payload['contents'][0]['parts'][0]['text']
            if 'Toopran' in text:
                return _gemini_ok(25.0)
            if 'Siddipet Urban' in text:
                return _gemini_ok(50.0)
            if 'Adilabad' in text:
                return _gemini_ok(180.0)
            if 'Rampur' in text:
                return _gemini_ambiguous()
            raise RuntimeError('Unexpected location')

        mock_call.side_effect = side_effect
        self._login('Ramesh Farmer', 'FarmerPass1')

        res = self.client.get('/api/equipment/marketplace/')
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        returned_names = {item['name'] for item in res.data['equipment']}

        # Included: <= 50 km (25 km and exact 50 km)
        self.assertEqual(returned_names, {'Near Tractor', 'Boundary Harvester'})

        # Excluded: >50km, unavailable, incomplete owner location, ambiguous, own equipment
        for excluded in [
            'Unavailable Plough',
            'Far Sprayer',
            'Incomplete Location Seeder',
            'Ambiguous Thresher',
            'Farmer Own Rotavator',
        ]:
            self.assertNotIn(excluded, returned_names)

        # Privacy & response shape checks
        for item in res.data['equipment']:
            self.assertNotIn('mobileNumber', item)
            self.assertNotIn('ownerMobile', item)
            self.assertNotIn('ownerId', item)
            self.assertIn('approximateDistanceKm', item)
            self.assertIn('AI-estimated approximate distance', item['distanceLabel'])
            self.assertEqual(item['availabilityStatus'], 'available')

        # Second request reuses cached Gemini results for matched pairs (no extra calls for near/50km)
        calls_first = mock_call.call_count
        res2 = self.client.get('/api/equipment/marketplace/')
        self.assertEqual(res2.status_code, status.HTTP_200_OK)
        self.assertEqual({item['name'] for item in res2.data['equipment']}, {'Near Tractor', 'Boundary Harvester'})
        # Only uncached error/ambiguous pairs (2) could be retried; the 2 matched pairs were cached
        self.assertLess(mock_call.call_count - calls_first, calls_first)

    @patch('equipment.distance_service._call_gemini_api')
    def test_gemini_failure_handled_without_crashing(self, mock_call):
        mock_call.side_effect = RuntimeError('API unavailable')
        self._login('Ramesh Farmer', 'FarmerPass1')
        res = self.client.get('/api/equipment/marketplace/')
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(res.data['equipment'], [])
