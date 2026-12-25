from datetime import date
from decimal import Decimal
import json
import urllib.error
from unittest.mock import patch

from django.core.cache import cache
from django.db import IntegrityError
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APITestCase

from accounts.models import AgroUser, Role, UserProfile
from .models import Crop, MandiPriceRecord
from .services import matches_crop


class MandiCropAPITests(APITestCase):
    def setUp(self):
        self.admin = self._create_user('Mandi Admin', '9000000011', Role.ADMIN)
        self.staff = self._create_user('Mandi Staff', '9000000012', Role.STAFF)
        self.farmer = self._create_user('Mandi Farmer', '9000000013', Role.FARMER)
        self.owner = self._create_user('Mandi Owner', '9000000014', Role.EQUIPMENT_OWNER)

    def _create_user(self, name, mobile, role):
        user = AgroUser.objects.create_user(
            full_name=name,
            password='Password123',
            role=role,
        )
        UserProfile.objects.create(
            user=user,
            mobile_number=mobile,
            village='Kandagatla',
            district='Suryapet',
            state='Telangana',
        )
        return user

    def test_unauthenticated_requests_rejected(self):
        res_farmer = self.client.get('/api/mandi/crops/')
        self.assertIn(res_farmer.status_code, (status.HTTP_401_UNAUTHORIZED, status.HTTP_403_FORBIDDEN))

        res_admin_list = self.client.get('/api/mandi/admin/crops/')
        self.assertIn(res_admin_list.status_code, (status.HTTP_401_UNAUTHORIZED, status.HTTP_403_FORBIDDEN))

        res_admin_post = self.client.post('/api/mandi/admin/crops/', {'name': 'Paddy'}, format='json')
        self.assertIn(res_admin_post.status_code, (status.HTTP_401_UNAUTHORIZED, status.HTTP_403_FORBIDDEN))

    def test_admin_can_crud_activate_deactivate_crops(self):
        self.client.force_authenticate(user=self.admin)

        # Create
        res = self.client.post(
            '/api/mandi/admin/crops/',
            {'name': '  Green   Chilli  '},
            format='json',
        )
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        crop = res.data['crop']
        crop_id = crop['id']
        self.assertEqual(crop['name'], 'Green Chilli')
        self.assertTrue(crop['isActive'])
        self.assertIsNotNone(crop['createdAt'])
        self.assertIsNotNone(crop['updatedAt'])

        # List
        list_res = self.client.get('/api/mandi/admin/crops/')
        self.assertEqual(list_res.status_code, status.HTTP_200_OK)
        self.assertEqual(len(list_res.data['crops']), 1)

        # Edit name
        edit_res = self.client.patch(
            f'/api/mandi/admin/crops/{crop_id}/',
            {'name': 'Chilli'},
            format='json',
        )
        self.assertEqual(edit_res.status_code, status.HTTP_200_OK)
        self.assertEqual(edit_res.data['crop']['name'], 'Chilli')

        # Deactivate
        deact_res = self.client.patch(
            f'/api/mandi/admin/crops/{crop_id}/',
            {'isActive': False},
            format='json',
        )
        self.assertEqual(deact_res.status_code, status.HTTP_200_OK)
        self.assertFalse(deact_res.data['crop']['isActive'])

        # Reactivate
        act_res = self.client.patch(
            f'/api/mandi/admin/crops/{crop_id}/',
            {'isActive': True},
            format='json',
        )
        self.assertEqual(act_res.status_code, status.HTTP_200_OK)
        self.assertTrue(act_res.data['crop']['isActive'])

        # Detail GET
        detail_res = self.client.get(f'/api/mandi/admin/crops/{crop_id}/')
        self.assertEqual(detail_res.status_code, status.HTTP_200_OK)
        self.assertEqual(detail_res.data['crop']['name'], 'Chilli')

        # Delete
        del_res = self.client.delete(f'/api/mandi/admin/crops/{crop_id}/')
        self.assertEqual(del_res.status_code, status.HTTP_200_OK)
        self.assertFalse(Crop.objects.filter(pk=crop_id).exists())

    def test_duplicate_crop_names_rejected(self):
        self.client.force_authenticate(user=self.admin)

        res1 = self.client.post('/api/mandi/admin/crops/', {'name': 'Paddy'}, format='json')
        self.assertEqual(res1.status_code, status.HTTP_201_CREATED)
        paddy_id = res1.data['crop']['id']

        res2 = self.client.post('/api/mandi/admin/crops/', {'name': '  paddy  '}, format='json')
        self.assertEqual(res2.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('name', res2.data['errors'])

        # Also test duplicate on update
        res3 = self.client.post('/api/mandi/admin/crops/', {'name': 'Cotton'}, format='json')
        cotton_id = res3.data['crop']['id']
        res4 = self.client.patch(
            f'/api/mandi/admin/crops/{cotton_id}/',
            {'name': 'PADDY'},
            format='json',
        )
        self.assertEqual(res4.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('name', res4.data['errors'])

        # Updating crop with its own name (different casing) should be allowed
        res5 = self.client.patch(
            f'/api/mandi/admin/crops/{paddy_id}/',
            {'name': 'Paddy'},
            format='json',
        )
        self.assertEqual(res5.status_code, status.HTTP_200_OK)

    def test_farmer_sees_active_crops_only(self):
        Crop.objects.create(name='Cotton', is_active=True)
        Crop.objects.create(name='Maize', is_active=False)
        Crop.objects.create(name='Paddy', is_active=True)

        self.client.force_authenticate(user=self.farmer)
        res = self.client.get('/api/mandi/crops/')
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        names = [c['name'] for c in res.data['crops']]
        self.assertEqual(names, ['Cotton', 'Paddy'])

    def test_non_admin_roles_cannot_manage_crops(self):
        crop = Crop.objects.create(name='Tomato', is_active=True)

        for user in (self.farmer, self.staff, self.owner):
            self.client.force_authenticate(user=user)
            self.assertEqual(
                self.client.get('/api/mandi/admin/crops/').status_code,
                status.HTTP_403_FORBIDDEN,
            )
            self.assertEqual(
                self.client.post('/api/mandi/admin/crops/', {'name': 'Onion'}, format='json').status_code,
                status.HTTP_403_FORBIDDEN,
            )
            self.assertEqual(
                self.client.get(f'/api/mandi/admin/crops/{crop.id}/').status_code,
                status.HTTP_403_FORBIDDEN,
            )
            self.assertEqual(
                self.client.patch(
                    f'/api/mandi/admin/crops/{crop.id}/',
                    {'name': 'Potato', 'isActive': False},
                    format='json',
                ).status_code,
                status.HTTP_403_FORBIDDEN,
            )
            self.assertEqual(
                self.client.delete(f'/api/mandi/admin/crops/{crop.id}/').status_code,
                status.HTTP_403_FORBIDDEN,
            )

        self.assertTrue(Crop.objects.filter(pk=crop.id, name='Tomato', is_active=True).exists())

    def test_invalid_crop_name_rejected(self):
        self.client.force_authenticate(user=self.admin)

        for bad_name in ('', '   ', 'A'):
            res = self.client.post('/api/mandi/admin/crops/', {'name': bad_name}, format='json')
            self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)
            self.assertIn('name', res.data['errors'])

    def test_model_enforces_case_insensitive_uniqueness(self):
        Crop.objects.create(name='Onion', is_active=True)
        with self.assertRaises(IntegrityError):
            Crop.objects.create(name='  onion  ', is_active=True)


class MandiPriceMatchingTests(APITestCase):
    def test_strict_crop_matching(self):
        # Exact & qualified matches
        self.assertTrue(matches_crop('Paddy', 'Paddy(Fine/Superfine/Grade A)'))
        self.assertTrue(matches_crop('paddy', 'Paddy'))
        self.assertTrue(matches_crop('Cotton', 'Cotton'))
        self.assertTrue(matches_crop('Bhindi', 'Bhindi(Ladies Finger)'))
        self.assertTrue(matches_crop('Ladies Finger', 'Bhindi(Ladies Finger)'))
        self.assertTrue(matches_crop('Groundnut', 'Groundnut pods(raw)'))
        self.assertTrue(matches_crop('Tomato', 'Tomato'))

        # Must NOT match unrelated crops
        self.assertFalse(matches_crop('Onion', 'Onion Green'))
        self.assertFalse(matches_crop('Banana', 'Banana - Green'))
        self.assertFalse(matches_crop('Paddy', 'Rice'))
        self.assertFalse(matches_crop('Green Chilli', 'Dry Chillies'))
        self.assertFalse(matches_crop('Red', 'Red Gram'))
        self.assertFalse(matches_crop('Cotton', 'Tomato'))


class MandiPricesAPIMockedTests(APITestCase):
    def setUp(self):
        cache.clear()
        self.farmer_hyderabad = self._create_farmer('Hyderabad Farmer', '9100000001', 'Hyderabad', 'Telangana')
        self.farmer_suryapet = self._create_farmer('Suryapet Farmer', '9100000002', 'Suryapet', 'Telangana')
        self.farmer_incomplete = self._create_farmer('Incomplete Farmer', '9100000003', 'Suryapet', '')
        Crop.objects.create(name='Paddy', is_active=True)
        Crop.objects.create(name='Tomato', is_active=True)
        Crop.objects.create(name='Maize', is_active=True)
        Crop.objects.create(name='Onion', is_active=False)  # inactive crop should not appear

    def _create_farmer(self, name, mobile, district, state):
        user = AgroUser.objects.create_user(
            full_name=name,
            password='Password123',
            role=Role.FARMER,
        )
        UserProfile.objects.create(
            user=user,
            mobile_number=mobile,
            village='Test Village',
            district=district,
            state=state,
        )
        return user

    def test_unauthenticated_and_write_methods_rejected(self):
        res = self.client.get('/api/mandi/prices/')
        self.assertIn(res.status_code, (status.HTTP_401_UNAUTHORIZED, status.HTTP_403_FORBIDDEN))

        self.client.force_authenticate(user=self.farmer_hyderabad)
        self.assertEqual(
            self.client.post('/api/mandi/prices/', {}, format='json').status_code,
            status.HTTP_405_METHOD_NOT_ALLOWED,
        )
        self.assertEqual(
            self.client.patch('/api/mandi/prices/', {}, format='json').status_code,
            status.HTTP_405_METHOD_NOT_ALLOWED,
        )
        self.assertEqual(
            self.client.delete('/api/mandi/prices/').status_code,
            status.HTTP_405_METHOD_NOT_ALLOWED,
        )

    def test_incomplete_location_returns_400(self):
        self.client.force_authenticate(user=self.farmer_incomplete)
        res = self.client.get('/api/mandi/prices/')
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(res.data['code'], 'missing_location')

    @patch('mandi.services._fetch_api_page')
    def test_fresh_fetch_strict_filtering_validation_and_cache_hit(self, mock_fetch):
        mock_fetch.return_value = (
            {
                'data': [
                    # Valid record for Hyderabad, Telangana
                    {
                        'date': '2026-12-25',
                        'state': 'Telangana',
                        'district': 'Hyderabad',
                        'market': 'RYTHU BAZAR MEHDIPATNAM',
                        'commodity': 'Tomato',
                        'variety': 'Deshi',
                        'grade': 'Grade A',
                        'min_price': 1100,
                        'max_price': 1300,
                        'modal_price': 1200,
                    },
                    # Valid qualified Paddy name for Hyderabad, Telangana
                    {
                        'date': '2026-12-25',
                        'state': 'Telangana',
                        'district': 'hyderabad',
                        'market': 'Bowenpally APMC',
                        'commodity': 'Paddy(Fine/Superfine/Grade A)',
                        'variety': '1001',
                        'grade': 'FAQ',
                        'min_price': 2300,
                        'max_price': 2500,
                        'modal_price': 2400,
                    },
                    # Different district in same state - MUST be dropped
                    {
                        'date': '2026-12-25',
                        'state': 'Telangana',
                        'district': 'Warangal',
                        'market': 'Cherial APMC',
                        'commodity': 'Maize',
                        'variety': 'Local',
                        'grade': 'FAQ',
                        'min_price': 2000,
                        'max_price': 2200,
                        'modal_price': 2100,
                    },
                    # Different state - MUST be dropped
                    {
                        'date': '2026-12-25',
                        'state': 'Andhra Pradesh',
                        'district': 'Hyderabad',
                        'market': 'Other APMC',
                        'commodity': 'Tomato',
                        'variety': 'Local',
                        'grade': 'FAQ',
                        'min_price': 900,
                        'max_price': 1000,
                        'modal_price': 950,
                    },
                    # Invalid price (min > max) - MUST be dropped
                    {
                        'date': '2026-12-25',
                        'state': 'Telangana',
                        'district': 'Hyderabad',
                        'market': 'Bad Market',
                        'commodity': 'Tomato',
                        'variety': 'Local',
                        'grade': 'FAQ',
                        'min_price': 2500,
                        'max_price': 1500,
                        'modal_price': 2000,
                    },
                    # Invalid negative price - MUST be dropped
                    {
                        'date': '2026-12-25',
                        'state': 'Telangana',
                        'district': 'Hyderabad',
                        'market': 'Neg Market',
                        'commodity': 'Tomato',
                        'variety': 'Local',
                        'grade': 'FAQ',
                        'min_price': -10,
                        'max_price': 100,
                        'modal_price': 50,
                    },
                ],
                'meta': {'total': 6},
            },
            'public, max-age=1800',
        )

        self.client.force_authenticate(user=self.farmer_hyderabad)
        res1 = self.client.get('/api/mandi/prices/')
        self.assertEqual(res1.status_code, status.HTTP_200_OK)
        self.assertFalse(res1.data['cached'])
        self.assertFalse(res1.data['staleFallback'])
        self.assertTrue(res1.data['hasData'])
        self.assertEqual(res1.data['unit'], '₹/quintal')
        self.assertEqual(res1.data['latestPriceDate'], '2026-12-25')
        self.assertEqual(mock_fetch.call_count, 1)

        # Only 2 valid Hyderabad records persisted
        self.assertEqual(MandiPriceRecord.objects.count(), 2)

        by_name = {c['cropName']: c for c in res1.data['crops']}
        self.assertNotIn('Onion', by_name)  # inactive
        self.assertTrue(by_name['Paddy']['available'])
        self.assertEqual(len(by_name['Paddy']['records']), 1)
        self.assertEqual(by_name['Paddy']['records'][0]['modalPrice'], 2400.0)
        self.assertTrue(by_name['Tomato']['available'])
        self.assertEqual(len(by_name['Tomato']['records']), 1)
        self.assertEqual(by_name['Tomato']['records'][0]['modalPrice'], 1200.0)
        self.assertFalse(by_name['Maize']['available'])
        self.assertEqual(by_name['Maize']['message'], 'Price currently unavailable for this crop.')

        # Second call hits cache without calling upstream API
        res2 = self.client.get('/api/mandi/prices/')
        self.assertEqual(res2.status_code, status.HTTP_200_OK)
        self.assertTrue(res2.data['cached'])
        self.assertFalse(res2.data['staleFallback'])
        self.assertEqual(mock_fetch.call_count, 1)

    @patch('mandi.services._fetch_api_page')
    def test_upstream_failure_uses_same_location_fallback_only(self, mock_fetch):
        # Seed old record for Hyderabad, Telangana ONLY
        MandiPriceRecord.objects.create(
            state='Telangana',
            district='Hyderabad',
            market='RYTHU BAZAR MEHDIPATNAM',
            commodity='Tomato',
            variety='Deshi',
            grade='Grade A',
            min_price=Decimal('1000.00'),
            max_price=Decimal('1200.00'),
            modal_price=Decimal('1100.00'),
            price_date=date(2026, 12, 20),
            fetched_at=timezone.now(),
        )

        mock_fetch.side_effect = urllib.error.HTTPError(
            url='https://api.dharun.dev/v1/mandi',
            code=503,
            msg='Service Unavailable',
            hdrs=None,
            fp=None,
        )

        # Hyderabad gets its own cached fallback with original date 2026-12-20
        self.client.force_authenticate(user=self.farmer_hyderabad)
        res_hyd = self.client.get('/api/mandi/prices/')
        self.assertEqual(res_hyd.status_code, status.HTTP_200_OK)
        self.assertTrue(res_hyd.data['cached'])
        self.assertTrue(res_hyd.data['staleFallback'])
        self.assertEqual(res_hyd.data['latestPriceDate'], '2026-12-20')
        self.assertIn('2026-12-20', res_hyd.data['notice'])

        # Suryapet MUST NOT receive Hyderabad's cached records
        self.client.force_authenticate(user=self.farmer_suryapet)
        res_sur = self.client.get('/api/mandi/prices/')
        self.assertEqual(res_sur.status_code, status.HTTP_503_SERVICE_UNAVAILABLE)

    @patch('mandi.services._fetch_api_page')
    def test_rate_limit_and_invalid_json_handled(self, mock_fetch):
        self.client.force_authenticate(user=self.farmer_suryapet)

        mock_fetch.side_effect = urllib.error.HTTPError(
            url='https://api.dharun.dev/v1/mandi',
            code=429,
            msg='Too Many Requests',
            hdrs=None,
            fp=None,
        )
        res_429 = self.client.get('/api/mandi/prices/')
        self.assertEqual(res_429.status_code, status.HTTP_429_TOO_MANY_REQUESTS)
        self.assertEqual(res_429.data['code'], 'rate_limited')

        mock_fetch.side_effect = json.JSONDecodeError('Expecting value', '{bad', 0)
        res_bad = self.client.get('/api/mandi/prices/')
        self.assertEqual(res_bad.status_code, status.HTTP_503_SERVICE_UNAVAILABLE)
        self.assertEqual(res_bad.data['code'], 'invalid_response')

    @patch('mandi.services._fetch_api_page')
    def test_empty_district_response(self, mock_fetch):
        mock_fetch.return_value = ({'data': [], 'meta': {'total': 0}}, 'public, max-age=1800')
        self.client.force_authenticate(user=self.farmer_suryapet)
        res = self.client.get('/api/mandi/prices/')
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertFalse(res.data['hasData'])
        self.assertIsNone(res.data['latestPriceDate'])
        self.assertIn('Suryapet', res.data['message'])
        for crop_entry in res.data['crops']:
            self.assertFalse(crop_entry['available'])
            self.assertEqual(crop_entry['message'], 'Price currently unavailable for this crop.')
