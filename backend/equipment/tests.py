from rest_framework import status
from rest_framework.test import APITestCase

from accounts.models import AgroUser, Role, UserProfile
from equipment.models import AvailabilityStatus, Equipment


class EquipmentOwnerAPITests(APITestCase):
    @classmethod
    def setUpTestData(cls):
        cls.owner1 = AgroUser.objects.create_user(
            full_name='Mahesh Reddy',
            password='OwnerPass1',
            role=Role.EQUIPMENT_OWNER,
        )
        UserProfile.objects.create(
            user=cls.owner1,
            mobile_number='9876501234',
            village='Siddipet',
            mandal='Siddipet Urban',
            district='Siddipet',
            state='Telangana',
        )

        cls.owner2 = AgroUser.objects.create_user(
            full_name='Raju Yadav',
            password='OwnerPass2',
            role=Role.EQUIPMENT_OWNER,
        )
        UserProfile.objects.create(
            user=cls.owner2,
            mobile_number='9876505678',
            village='Gajwel',
            mandal='Gajwel',
            district='Siddipet',
            state='Telangana',
        )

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

    def _login(self, username, password):
        res = self.client.post(
            '/api/auth/login',
            {'username': username, 'password': password},
            format='json',
        )
        self.assertEqual(res.status_code, status.HTTP_200_OK)

    def test_unauthenticated_requests_rejected(self):
        self.assertEqual(self.client.get('/api/equipment/owner/').status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertEqual(
            self.client.post(
                '/api/equipment/',
                {'name': 'John Deere Tractor', 'category': 'tractor', 'hourlyPrice': '500'},
                format='json',
            ).status_code,
            status.HTTP_401_UNAUTHORIZED,
        )

    def test_owner_crud_lifecycle_and_owner_override_protection(self):
        self._login('Mahesh Reddy', 'OwnerPass1')

        # Create equipment (ignores spoofed ownerId in payload)
        create_res = self.client.post(
            '/api/equipment/',
            {
                'name': 'Mahindra 575 Tractor',
                'category': 'tractor',
                'hourlyPrice': '650',
                'ownerId': self.owner2.id,
            },
            format='json',
        )
        self.assertEqual(create_res.status_code, status.HTTP_201_CREATED)
        eq = create_res.data['equipment']
        eq_id = eq['id']
        self.assertEqual(eq['ownerId'], self.owner1.id)
        self.assertEqual(eq['hourlyPrice'], '650.00')
        self.assertEqual(eq['availabilityStatus'], AvailabilityStatus.AVAILABLE)
        self.assertEqual(eq['location']['mandal'], 'Siddipet Urban')
        self.assertEqual(eq['location']['state'], 'Telangana')

        # View owner's equipment list
        list_res = self.client.get('/api/equipment/owner/')
        self.assertEqual(list_res.status_code, status.HTTP_200_OK)
        self.assertEqual(len(list_res.data['equipment']), 1)

        # View individual equipment details
        detail_res = self.client.get(f'/api/equipment/{eq_id}/')
        self.assertEqual(detail_res.status_code, status.HTTP_200_OK)
        self.assertEqual(detail_res.data['equipment']['name'], 'Mahindra 575 Tractor')

        # Update name, category, and hourly price
        update_res = self.client.patch(
            f'/api/equipment/{eq_id}/',
            {
                'name': 'Mahindra 575 DI Tractor',
                'category': 'harvester',
                'hourlyPrice': '750.50',
            },
            format='json',
        )
        self.assertEqual(update_res.status_code, status.HTTP_200_OK)
        self.assertEqual(update_res.data['equipment']['name'], 'Mahindra 575 DI Tractor')
        self.assertEqual(update_res.data['equipment']['category'], 'harvester')
        self.assertEqual(update_res.data['equipment']['hourlyPrice'], '750.50')

        # Change availability to unavailable and back
        avail_res = self.client.patch(
            f'/api/equipment/{eq_id}/',
            {'availabilityStatus': 'unavailable'},
            format='json',
        )
        self.assertEqual(avail_res.status_code, status.HTTP_200_OK)
        self.assertEqual(avail_res.data['equipment']['availabilityStatus'], 'unavailable')

        # Delete own equipment
        del_res = self.client.delete(f'/api/equipment/{eq_id}/')
        self.assertEqual(del_res.status_code, status.HTTP_200_OK)
        self.assertFalse(Equipment.objects.filter(pk=eq_id).exists())

    def test_cross_owner_access_blocked(self):
        self._login('Mahesh Reddy', 'OwnerPass1')
        create_res = self.client.post(
            '/api/equipment/',
            {'name': 'Rotary Tiller', 'category': 'rotavator', 'hourlyPrice': '400'},
            format='json',
        )
        eq_id = create_res.data['equipment']['id']

        # Login as second owner
        self.client.post('/api/auth/logout')
        self._login('Raju Yadav', 'OwnerPass2')

        # Owner2's list does not include Owner1's equipment
        list_res = self.client.get('/api/equipment/owner/')
        self.assertEqual(list_res.status_code, status.HTTP_200_OK)
        self.assertEqual(len(list_res.data['equipment']), 0)

        # Owner2 cannot view, edit, or delete Owner1's equipment
        self.assertEqual(self.client.get(f'/api/equipment/{eq_id}/').status_code, status.HTTP_403_FORBIDDEN)
        self.assertEqual(
            self.client.patch(f'/api/equipment/{eq_id}/', {'hourlyPrice': '100'}, format='json').status_code,
            status.HTTP_403_FORBIDDEN,
        )
        self.assertEqual(self.client.delete(f'/api/equipment/{eq_id}/').status_code, status.HTTP_403_FORBIDDEN)

    def test_non_owner_roles_rejected(self):
        for username, pw in [
            ('Ramesh Farmer', 'FarmerPass1'),
            ('Agro Admin', 'Admin@1234'),
            ('Agro Staff', 'Staff@1234'),
        ]:
            self.client.post('/api/auth/logout')
            self._login(username, pw)
            self.assertEqual(self.client.get('/api/equipment/owner/').status_code, status.HTTP_403_FORBIDDEN)
            self.assertEqual(
                self.client.post(
                    '/api/equipment/',
                    {'name': 'Power Sprayer', 'category': 'sprayer', 'hourlyPrice': '250'},
                    format='json',
                ).status_code,
                status.HTTP_403_FORBIDDEN,
            )

    def test_equipment_validation_rejects_invalid_fields_and_non_positive_price(self):
        self._login('Mahesh Reddy', 'OwnerPass1')

        bad_name = self.client.post(
            '/api/equipment/',
            {'name': 'A', 'category': 'tractor', 'hourlyPrice': '500'},
            format='json',
        )
        self.assertEqual(bad_name.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('name', bad_name.data['errors'])

        bad_cat = self.client.post(
            '/api/equipment/',
            {'name': 'Valid Tractor', 'category': 'airplane', 'hourlyPrice': '500'},
            format='json',
        )
        self.assertEqual(bad_cat.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('category', bad_cat.data['errors'])

        zero_price = self.client.post(
            '/api/equipment/',
            {'name': 'Valid Tractor', 'category': 'tractor', 'hourlyPrice': '0'},
            format='json',
        )
        self.assertEqual(zero_price.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('hourlyPrice', zero_price.data['errors'])

        neg_price = self.client.post(
            '/api/equipment/',
            {'name': 'Valid Tractor', 'category': 'tractor', 'hourlyPrice': '-150'},
            format='json',
        )
        self.assertEqual(neg_price.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('hourlyPrice', neg_price.data['errors'])
