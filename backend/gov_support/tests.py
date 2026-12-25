from rest_framework import status
from rest_framework.test import APITestCase

from accounts.models import AgroUser, Role, UserProfile
from gov_support.models import GovernmentSupport


class GovernmentSupportAPITests(APITestCase):
    @classmethod
    def setUpTestData(cls):
        cls.admin_user = AgroUser.objects.create_superuser(
            full_name='Gov Admin',
            password='AdminPass1',
        )
        UserProfile.objects.create(
            user=cls.admin_user,
            mobile_number='9000010001',
            village='Head Office',
            mandal='Khairatabad',
            district='Hyderabad',
            state='Telangana',
        )

        cls.staff_user = AgroUser.objects.create_user(
            full_name='Gov Staff',
            password='StaffPass1',
            role=Role.STAFF,
            is_staff=True,
        )
        UserProfile.objects.create(
            user=cls.staff_user,
            mobile_number='9000010002',
            village='Field Office',
            mandal='Hanamkonda',
            district='Warangal',
            state='Telangana',
        )

        cls.farmer = AgroUser.objects.create_user(
            full_name='Gov Farmer',
            password='FarmerPass1',
            role=Role.FARMER,
        )
        UserProfile.objects.create(
            user=cls.farmer,
            mobile_number='9000010003',
            village='Narsapur',
            mandal='Narsapur',
            district='Medak',
            state='Telangana',
        )

        cls.owner = AgroUser.objects.create_user(
            full_name='Gov Owner',
            password='OwnerPass1',
            role=Role.EQUIPMENT_OWNER,
        )
        UserProfile.objects.create(
            user=cls.owner,
            mobile_number='9000010004',
            village='Siddipet',
            mandal='Siddipet Urban',
            district='Siddipet',
            state='Telangana',
        )

    def _login(self, username, password):
        res = self.client.post(
            '/api/auth/login',
            {'username': username, 'password': password},
            format='json',
        )
        self.assertEqual(res.status_code, status.HTTP_200_OK)

    def test_unauthenticated_and_non_admin_permissions(self):
        # Unauthenticated blocked everywhere
        self.assertEqual(self.client.get('/api/gov-support/').status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertEqual(self.client.get('/api/gov-support/admin/').status_code, status.HTTP_401_UNAUTHORIZED)

        # Farmer, Equipment Owner, and Staff cannot access admin endpoints
        for username, pw in [
            ('Gov Farmer', 'FarmerPass1'),
            ('Gov Owner', 'OwnerPass1'),
            ('Gov Staff', 'StaffPass1'),
        ]:
            self.client.post('/api/auth/logout')
            self._login(username, pw)
            self.assertEqual(self.client.get('/api/gov-support/admin/').status_code, status.HTTP_403_FORBIDDEN)
            self.assertEqual(
                self.client.post(
                    '/api/gov-support/admin/',
                    {
                        'name': 'Unauthorized Entry',
                        'category': 'schemes',
                        'shortDescription': 'Test desc',
                        'eligibility': 'Test elig',
                        'howToApply': 'Test apply',
                        'requiredDocuments': ['Aadhaar card'],
                        'officialSourceUrl': 'https://www.myscheme.gov.in/',
                        'lastVerifiedDate': '2026-12-25',
                    },
                    format='json',
                ).status_code,
                status.HTTP_403_FORBIDDEN,
            )

    def test_admin_crud_and_validation(self):
        self._login('Gov Admin', 'AdminPass1')

        # Invalid data rejected
        bad = self.client.post(
            '/api/gov-support/admin/',
            {
                'name': 'A',
                'category': 'insurance',
                'shortDescription': '',
                'eligibility': 'All farmers',
                'howToApply': 'Online',
                'requiredDocuments': [],
                'officialSourceUrl': 'not-a-url',
                'lastVerifiedDate': '2026-12-25',
            },
            format='json',
        )
        self.assertEqual(bad.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('name', bad.data['errors'])
        self.assertIn('category', bad.data['errors'])
        self.assertIn('requiredDocuments', bad.data['errors'])
        self.assertIn('officialSourceUrl', bad.data['errors'])

        # Admin adds one entry in each of the 3 categories
        scheme = self.client.post(
            '/api/gov-support/admin/',
            {
                'name': 'PM-KISAN Sample Entry',
                'category': 'schemes',
                'shortDescription': 'Income support for eligible landholding farmer families.',
                'eligibility': 'Small and marginal landholding farmer families.',
                'howToApply': 'Apply through the official PM-KISAN portal.',
                'requiredDocuments': ['Aadhaar card', 'Land records', 'Bank passbook'],
                'officialSourceUrl': 'https://pmkisan.gov.in/',
                'officialApplicationUrl': 'https://pmkisan.gov.in/',
                'lastVerifiedDate': '2026-12-25',
                'isActive': True,
            },
            format='json',
        )
        self.assertEqual(scheme.status_code, status.HTTP_201_CREATED)
        scheme_id = scheme.data['entry']['id']

        loan = self.client.post(
            '/api/gov-support/admin/',
            {
                'name': 'Kisan Credit Card Loan Entry',
                'category': 'loans',
                'shortDescription': 'Short-term crop credit support through banks.',
                'eligibility': 'Farmers cultivating crops.',
                'howToApply': 'Contact the concerned bank branch.',
                'requiredDocuments': ['Aadhaar card', 'Land records'],
                'officialSourceUrl': 'https://www.myscheme.gov.in/',
                'lastVerifiedDate': '2026-12-25',
                'isActive': True,
            },
            format='json',
        )
        self.assertEqual(loan.status_code, status.HTTP_201_CREATED)
        loan_id = loan.data['entry']['id']

        subsidy = self.client.post(
            '/api/gov-support/admin/',
            {
                'name': 'Drip Irrigation Subsidy Entry',
                'category': 'subsidies',
                'shortDescription': 'Subsidy support for micro-irrigation equipment.',
                'eligibility': 'Farmers with agricultural land.',
                'howToApply': 'Visit the nearest agriculture department office.',
                'requiredDocuments': ['Aadhaar card', 'Bank passbook', 'Land records'],
                'officialSourceUrl': 'https://www.myscheme.gov.in/',
                'lastVerifiedDate': '2026-12-25',
                'isActive': True,
            },
            format='json',
        )
        self.assertEqual(subsidy.status_code, status.HTTP_201_CREATED)
        subsidy_id = subsidy.data['entry']['id']

        # Admin search & filter
        all_res = self.client.get('/api/gov-support/admin/')
        self.assertEqual(len(all_res.data['entries']), 3)
        loans_only = self.client.get('/api/gov-support/admin/?category=loans')
        self.assertEqual(len(loans_only.data['entries']), 1)
        search_res = self.client.get('/api/gov-support/admin/?search=Drip')
        self.assertEqual(len(search_res.data['entries']), 1)

        # Admin edits entry & marks inactive
        edit_res = self.client.patch(
            f'/api/gov-support/admin/{loan_id}/',
            {'name': 'Updated KCC Loan Entry', 'isActive': False},
            format='json',
        )
        self.assertEqual(edit_res.status_code, status.HTTP_200_OK)
        self.assertEqual(edit_res.data['entry']['name'], 'Updated KCC Loan Entry')
        self.assertFalse(edit_res.data['entry']['isActive'])

        # Farmer sees only active entries in each category
        self.client.post('/api/auth/logout')
        self._login('Gov Farmer', 'FarmerPass1')

        self.assertEqual(len(self.client.get('/api/gov-support/?category=schemes').data['entries']), 1)
        self.assertEqual(len(self.client.get('/api/gov-support/?category=loans').data['entries']), 0)
        self.assertEqual(len(self.client.get('/api/gov-support/?category=subsidies').data['entries']), 1)

        # Inactive entry returns 404 on farmer detail
        self.assertEqual(
            self.client.get(f'/api/gov-support/{loan_id}/').status_code,
            status.HTTP_404_NOT_FOUND,
        )

        # Farmer opens active scheme detail and searches
        detail = self.client.get(f'/api/gov-support/{scheme_id}/')
        self.assertEqual(detail.status_code, status.HTTP_200_OK)
        self.assertEqual(detail.data['entry']['name'], 'PM-KISAN Sample Entry')
        self.assertEqual(len(detail.data['entry']['requiredDocuments']), 3)
        self.assertEqual(
            len(self.client.get('/api/gov-support/?category=schemes&search=PM-KISAN').data['entries']),
            1,
        )

        # Admin reactivates loan & deletes subsidy
        self.client.post('/api/auth/logout')
        self._login('Gov Admin', 'AdminPass1')
        self.assertEqual(
            self.client.patch(f'/api/gov-support/admin/{loan_id}/', {'isActive': True}, format='json').status_code,
            status.HTTP_200_OK,
        )
        self.assertEqual(
            self.client.delete(f'/api/gov-support/admin/{subsidy_id}/').status_code,
            status.HTTP_200_OK,
        )
        self.assertFalse(GovernmentSupport.objects.filter(pk=subsidy_id).exists())

        # Farmer now sees reactivated loan and no longer sees deleted subsidy
        self.client.post('/api/auth/logout')
        self._login('Gov Farmer', 'FarmerPass1')
        self.assertEqual(len(self.client.get('/api/gov-support/?category=loans').data['entries']), 1)
        self.assertEqual(len(self.client.get('/api/gov-support/?category=subsidies').data['entries']), 0)
