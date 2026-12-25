from rest_framework import status
from rest_framework.test import APITestCase

from accounts.models import AgroUser, Role, UserProfile


class AgroAuthAPITests(APITestCase):
    @classmethod
    def setUpTestData(cls):
        cls.admin_user = AgroUser.objects.create_superuser(
            full_name='Agro Admin',
            password='Admin@1234',
        )
        UserProfile.objects.create(
            user=cls.admin_user,
            mobile_number='9000000001',
            village='Head Office',
            district='Hyderabad',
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
            district='Warangal',
        )

    def test_farmer_registration_with_mobile_as_password_and_change_password(self):
        res = self.client.post(
            '/api/auth/register',
            {
                'role': 'farmer',
                'fullName': 'Ramesh Kumar',
                'mobileNumber': '+91 98765 43210',
                'village': 'Narsapur',
                'mandal': 'Narsapur',
                'district': 'Medak',
                'state': 'Telangana',
                'useMobileAsPassword': True,
            },
            format='json',
        )
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        self.assertEqual(res.data['user']['mobileNumber'], '9876543210')
        self.assertEqual(res.data['user']['mandal'], 'Narsapur')
        self.assertEqual(res.data['user']['state'], 'Telangana')
        self.assertEqual(res.data['user']['role'], 'farmer')
        self.assertTrue(res.data['user']['mustChangePassword'])

        # Password is hashed with Django PBKDF2, never plaintext
        db_user = AgroUser.objects.get(username_key='ramesh kumar')
        self.assertTrue(db_user.password.startswith('pbkdf2_sha256$'))
        self.assertNotIn('9876543210', db_user.password)
        self.assertEqual(db_user.profile.village, 'Narsapur')
        self.assertEqual(db_user.profile.mandal, 'Narsapur')
        self.assertEqual(db_user.profile.state, 'Telangana')

        # Logout and verify unauthenticated access returns 401
        self.assertEqual(self.client.post('/api/auth/logout').status_code, status.HTTP_200_OK)
        self.assertEqual(self.client.get('/api/auth/me').status_code, status.HTTP_401_UNAUTHORIZED)

        # Wrong password rejected
        bad = self.client.post(
            '/api/auth/login',
            {'username': 'Ramesh Kumar', 'password': 'wrong'},
            format='json',
        )
        self.assertEqual(bad.status_code, status.HTTP_401_UNAUTHORIZED)

        # Login with registered farmer name (case-insensitive) + mobile number
        login_res = self.client.post(
            '/api/auth/login',
            {'username': 'ramesh kumar', 'password': '9876543210'},
            format='json',
        )
        self.assertEqual(login_res.status_code, status.HTTP_200_OK)

        # Change password
        change_res = self.client.post(
            '/api/auth/change-password',
            {'currentPassword': '9876543210', 'newPassword': 'NewFarmerPass1'},
            format='json',
        )
        self.assertEqual(change_res.status_code, status.HTTP_200_OK)
        self.assertFalse(change_res.data['user']['mustChangePassword'])

        # Old password rejected, new password accepted
        self.client.post('/api/auth/logout')
        self.assertEqual(
            self.client.post(
                '/api/auth/login',
                {'username': 'Ramesh Kumar', 'password': '9876543210'},
                format='json',
            ).status_code,
            status.HTTP_401_UNAUTHORIZED,
        )
        self.assertEqual(
            self.client.post(
                '/api/auth/login',
                {'username': 'Ramesh Kumar', 'password': 'NewFarmerPass1'},
                format='json',
            ).status_code,
            status.HTTP_200_OK,
        )

    def test_custom_password_mobile_validation_and_duplicates(self):
        # Invalid mobile
        bad_mobile = self.client.post(
            '/api/auth/register',
            {
                'role': 'farmer',
                'fullName': 'Suresh Babu',
                'mobileNumber': '12345',
                'village': 'Guntur',
                'district': 'Guntur',
                'password': 'password123',
            },
            format='json',
        )
        self.assertEqual(bad_mobile.status_code, status.HTTP_400_BAD_REQUEST)

        # Valid registration
        ok = self.client.post(
            '/api/auth/register',
            {
                'role': 'farmer',
                'fullName': 'Suresh Babu',
                'mobileNumber': '9123456789',
                'village': 'Guntur',
                'mandal': 'Guntur East',
                'district': 'Guntur',
                'state': 'Andhra Pradesh',
                'password': 'password123',
            },
            format='json',
        )
        self.assertEqual(ok.status_code, status.HTTP_201_CREATED)
        self.assertFalse(ok.data['user']['mustChangePassword'])

        # Duplicate mobile
        dup_mobile = self.client.post(
            '/api/auth/register',
            {
                'role': 'farmer',
                'fullName': 'Different Farmer',
                'mobileNumber': '9123456789',
                'village': 'Tenali',
                'mandal': 'Tenali',
                'district': 'Guntur',
                'state': 'Andhra Pradesh',
                'password': 'password123',
            },
            format='json',
        )
        self.assertEqual(dup_mobile.status_code, status.HTTP_409_CONFLICT)

        # Duplicate name
        dup_name = self.client.post(
            '/api/auth/register',
            {
                'role': 'equipment_owner',
                'fullName': 'suresh babu',
                'mobileNumber': '9988776655',
                'village': 'Tenali',
                'mandal': 'Tenali',
                'district': 'Guntur',
                'state': 'Andhra Pradesh',
                'password': 'password123',
            },
            format='json',
        )
        self.assertEqual(dup_name.status_code, status.HTTP_409_CONFLICT)

    def test_role_based_permissions(self):
        # Cannot self-register as admin
        self.assertEqual(
            self.client.post(
                '/api/auth/register',
                {
                    'role': 'admin',
                    'fullName': 'Fake Admin',
                    'mobileNumber': '9888877777',
                    'village': 'Test',
                    'district': 'Test',
                    'password': 'password123',
                },
                format='json',
            ).status_code,
            status.HTTP_400_BAD_REQUEST,
        )

        # Equipment Owner permissions
        owner_reg = self.client.post(
            '/api/auth/register',
            {
                'role': 'equipment_owner',
                'fullName': 'Mahesh Reddy',
                'mobileNumber': '9876501234',
                'village': 'Siddipet',
                'mandal': 'Siddipet Urban',
                'district': 'Siddipet',
                'state': 'Telangana',
                'password': 'tractorPassword',
            },
            format='json',
        )
        self.assertEqual(owner_reg.status_code, status.HTTP_201_CREATED)
        self.assertEqual(owner_reg.data['user']['mandal'], 'Siddipet Urban')
        self.assertEqual(self.client.get('/api/owner/dashboard').status_code, status.HTTP_200_OK)
        self.assertEqual(self.client.get('/api/farmer/dashboard').status_code, status.HTTP_403_FORBIDDEN)
        self.assertEqual(self.client.get('/api/admin/users').status_code, status.HTTP_403_FORBIDDEN)

        # Staff permissions
        self.client.post('/api/auth/logout')
        self.assertEqual(
            self.client.post(
                '/api/auth/login',
                {'username': 'Agro Staff', 'password': 'Staff@1234'},
                format='json',
            ).status_code,
            status.HTTP_200_OK,
        )
        self.assertEqual(self.client.get('/api/admin/users').status_code, status.HTTP_200_OK)
        self.assertEqual(
            self.client.post(
                '/api/admin/users',
                {
                    'fullName': 'Blocked Staff',
                    'mobileNumber': '9777766661',
                    'village': 'Warangal',
                    'district': 'Warangal',
                    'role': 'staff',
                    'password': 'password123',
                },
                format='json',
            ).status_code,
            status.HTTP_403_FORBIDDEN,
        )

        # Admin permissions
        self.client.post('/api/auth/logout')
        self.assertEqual(
            self.client.post(
                '/api/auth/login',
                {'username': 'Agro Admin', 'password': 'Admin@1234'},
                format='json',
            ).status_code,
            status.HTTP_200_OK,
        )
        create_res = self.client.post(
            '/api/admin/users',
            {
                'fullName': 'Kiran Staff',
                'mobileNumber': '9777766666',
                'village': 'Warangal',
                'district': 'Warangal',
                'role': 'staff',
                'password': 'KiranPassword1',
            },
            format='json',
        )
        self.assertEqual(create_res.status_code, status.HTTP_201_CREATED)
        self.assertEqual(create_res.data['user']['role'], 'staff')

    def test_mandal_validation_and_existing_profile_update(self):
        # Missing or invalid mandal rejected during registration
        missing_mandal = self.client.post(
            '/api/auth/register',
            {
                'role': 'farmer',
                'fullName': 'Kiran Rao',
                'mobileNumber': '9876522222',
                'village': 'Gajwel',
                'mandal': '',
                'district': 'Siddipet',
                'state': 'Telangana',
                'password': 'password123',
            },
            format='json',
        )
        self.assertEqual(missing_mandal.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('mandal', missing_mandal.data['errors'])

        # Login as existing Agro Staff (who has empty mandal/state initially)
        self.assertEqual(
            self.client.post(
                '/api/auth/login',
                {'username': 'Agro Staff', 'password': 'Staff@1234'},
                format='json',
            ).status_code,
            status.HTTP_200_OK,
        )

        # Retrieve existing profile
        me_res = self.client.get('/api/auth/me')
        self.assertEqual(me_res.status_code, status.HTTP_200_OK)
        self.assertEqual(me_res.data['user']['mandal'], '')

        # Invalid mandal rejected on profile update
        bad_update = self.client.patch(
            '/api/auth/me',
            {'mandal': 'a'},
            format='json',
        )
        self.assertEqual(bad_update.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('mandal', bad_update.data['errors'])

        # Valid profile update preserves existing fields and saves mandal/state
        update_res = self.client.patch(
            '/api/auth/me',
            {'mandal': 'Hanamkonda', 'state': 'Telangana'},
            format='json',
        )
        self.assertEqual(update_res.status_code, status.HTTP_200_OK)
        self.assertEqual(update_res.data['user']['mandal'], 'Hanamkonda')
        self.assertEqual(update_res.data['user']['state'], 'Telangana')
        self.assertEqual(update_res.data['user']['village'], 'Field Office')

        self.staff_user.refresh_from_db()
        self.assertEqual(self.staff_user.profile.mandal, 'Hanamkonda')
        self.assertEqual(self.staff_user.profile.state, 'Telangana')
