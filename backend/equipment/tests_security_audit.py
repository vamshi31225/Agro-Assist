import json
import threading
from datetime import timedelta
from decimal import Decimal
from unittest.mock import patch

from django.core.cache import cache
from django.db import connections
from django.test import TransactionTestCase, override_settings
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APIClient, APITestCase

from accounts.models import AgroUser, Role, UserProfile
from equipment.models import AvailabilityStatus, Booking, BookingStatus, Equipment, EquipmentCategory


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


@override_settings(GEMINI_API_KEY='test-dummy-key', GEMINI_MODEL='gemini-3.1-flash-lite')
class Phase2SecurityAndWorkflowAuditTests(APITestCase):
    @classmethod
    def setUpTestData(cls):
        cls.staff_user = AgroUser.objects.create_user(
            full_name='Audit Staff',
            password='StaffPass1',
            role=Role.STAFF,
            is_staff=True,
        )
        UserProfile.objects.create(
            user=cls.staff_user,
            mobile_number='9000000012',
            village='Field Office',
            mandal='Hanamkonda',
            district='Warangal',
            state='Telangana',
        )

        cls.admin_user = AgroUser.objects.create_superuser(
            full_name='Audit Admin',
            password='AdminPass1',
        )
        UserProfile.objects.create(
            user=cls.admin_user,
            mobile_number='9000000011',
            village='Head Office',
            mandal='Khairatabad',
            district='Hyderabad',
            state='Telangana',
        )

    def setUp(self):
        cache.clear()

    @patch('equipment.distance_service._call_gemini_api')
    def test_end_to_end_farmer_and_owner_workflow_and_role_matrix(self, mock_gemini):
        mock_gemini.return_value = _gemini_ok(22.5)

        farmer_client = APIClient()
        owner_client = APIClient()
        staff_client = APIClient()
        admin_client = APIClient()
        anon_client = APIClient()

        # 1. Register Owner & Farmer with Village, Mandal, District, State
        reg_owner = owner_client.post(
            '/api/auth/register',
            {
                'role': 'equipment_owner',
                'fullName': 'Audit Owner',
                'mobileNumber': '9876599001',
                'village': 'Siddipet',
                'mandal': 'Siddipet Urban',
                'district': 'Siddipet',
                'state': 'Telangana',
                'password': 'OwnerPassword1',
            },
            format='json',
        )
        self.assertEqual(reg_owner.status_code, status.HTTP_201_CREATED)

        reg_farmer = farmer_client.post(
            '/api/auth/register',
            {
                'role': 'farmer',
                'fullName': 'Audit Farmer',
                'mobileNumber': '9876599002',
                'village': 'Narsapur',
                'mandal': 'Narsapur',
                'district': 'Medak',
                'state': 'Telangana',
                'password': 'FarmerPassword1',
            },
            format='json',
        )
        self.assertEqual(reg_farmer.status_code, status.HTTP_201_CREATED)

        # 2. Owner adds equipment
        eq_res = owner_client.post(
            '/api/equipment/',
            {'name': 'Audit Tractor', 'category': 'tractor', 'hourlyPrice': '500'},
            format='json',
        )
        self.assertEqual(eq_res.status_code, status.HTTP_201_CREATED)
        eq_id = eq_res.data['equipment']['id']

        # 3. Farmer views Nearby Equipment (50 km filter + AI disclaimer, no owner mobile)
        mkt = farmer_client.get('/api/equipment/marketplace/')
        self.assertEqual(mkt.status_code, status.HTTP_200_OK)
        self.assertEqual(len(mkt.data['equipment']), 1)
        self.assertIn('AI-estimated approximate distance', mkt.data['equipment'][0]['distanceLabel'])
        self.assertNotIn('mobileNumber', mkt.data['equipment'][0])

        # 4. Farmer submits booking with spoofed farmerId/ownerId (must be ignored)
        start = timezone.now() + timedelta(hours=3)
        end = start + timedelta(hours=2, minutes=15)
        book_res = farmer_client.post(
            '/api/equipment/bookings/',
            {
                'equipmentId': eq_id,
                'startTime': start.isoformat(),
                'endTime': end.isoformat(),
                'farmerId': 99999,
                'ownerId': 99999,
            },
            format='json',
        )
        self.assertEqual(book_res.status_code, status.HTTP_201_CREATED)
        booking_id = book_res.data['booking']['id']
        self.assertEqual(book_res.data['booking']['billableHours'], 3)
        self.assertEqual(book_res.data['booking']['totalEstimatedCost'], '1500.00')
        self.assertEqual(book_res.data['booking']['farmerName'], 'Audit Farmer')
        self.assertEqual(book_res.data['booking']['ownerName'], 'Audit Owner')

        # 5. Cross-role security matrix
        # Farmer cannot accept/reject/complete
        self.assertEqual(
            farmer_client.post(f'/api/equipment/owner/bookings/{booking_id}/accept/').status_code,
            status.HTTP_403_FORBIDDEN,
        )
        self.assertEqual(
            farmer_client.post(f'/api/equipment/owner/bookings/{booking_id}/reject/').status_code,
            status.HTTP_403_FORBIDDEN,
        )
        # Owner cannot cancel on behalf of Farmer
        self.assertEqual(
            owner_client.post(f'/api/equipment/bookings/{booking_id}/cancel/').status_code,
            status.HTTP_403_FORBIDDEN,
        )
        # Unauthenticated rejected with 401
        self.assertEqual(anon_client.get('/api/equipment/marketplace/').status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertEqual(anon_client.get('/api/equipment/bookings/').status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertEqual(anon_client.get('/api/equipment/owner/bookings/').status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertEqual(anon_client.patch('/api/auth/me', {'mandal': 'Test'}, format='json').status_code, status.HTTP_401_UNAUTHORIZED)

        # Staff & Admin cannot access Farmer marketplace or Owner booking endpoints
        staff_client.post('/api/auth/login', {'username': 'Audit Staff', 'password': 'StaffPass1'}, format='json')
        admin_client.post('/api/auth/login', {'username': 'Audit Admin', 'password': 'AdminPass1'}, format='json')
        for client in (staff_client, admin_client):
            self.assertEqual(client.get('/api/equipment/marketplace/').status_code, status.HTTP_403_FORBIDDEN)
            self.assertEqual(client.get('/api/equipment/owner/').status_code, status.HTTP_403_FORBIDDEN)
            self.assertEqual(client.get('/api/equipment/bookings/').status_code, status.HTTP_403_FORBIDDEN)
            self.assertEqual(client.get('/api/equipment/owner/bookings/').status_code, status.HTTP_403_FORBIDDEN)

        # Admin/Staff can access /api/admin/users; Farmer/Owner cannot
        self.assertEqual(staff_client.get('/api/admin/users').status_code, status.HTTP_200_OK)
        self.assertEqual(admin_client.get('/api/admin/users').status_code, status.HTTP_200_OK)
        self.assertEqual(farmer_client.get('/api/admin/users').status_code, status.HTTP_403_FORBIDDEN)
        self.assertEqual(owner_client.get('/api/admin/users').status_code, status.HTTP_403_FORBIDDEN)

        # 6. Owner accepts, then completes booking; equipment with booking cannot be deleted
        self.assertEqual(
            owner_client.post(f'/api/equipment/owner/bookings/{booking_id}/accept/').status_code,
            status.HTTP_200_OK,
        )
        self.assertEqual(
            owner_client.post(f'/api/equipment/owner/bookings/{booking_id}/complete/').status_code,
            status.HTTP_200_OK,
        )
        self.assertEqual(
            owner_client.delete(f'/api/equipment/{eq_id}/').status_code,
            status.HTTP_409_CONFLICT,
        )


class ConcurrentBookingAcceptanceTests(TransactionTestCase):
    def setUp(self):
        self.owner = AgroUser.objects.create_user(
            full_name='Concurrent Owner',
            password='OwnerPassword1',
            role=Role.EQUIPMENT_OWNER,
        )
        UserProfile.objects.create(
            user=self.owner,
            mobile_number='9876588001',
            village='Siddipet',
            mandal='Siddipet',
            district='Siddipet',
            state='Telangana',
        )
        self.farmer1 = AgroUser.objects.create_user(
            full_name='Concurrent Farmer 1',
            password='FarmerPassword1',
            role=Role.FARMER,
        )
        UserProfile.objects.create(
            user=self.farmer1,
            mobile_number='9876588002',
            village='Narsapur',
            mandal='Narsapur',
            district='Medak',
            state='Telangana',
        )
        self.farmer2 = AgroUser.objects.create_user(
            full_name='Concurrent Farmer 2',
            password='FarmerPassword2',
            role=Role.FARMER,
        )
        UserProfile.objects.create(
            user=self.farmer2,
            mobile_number='9876588003',
            village='Toopran',
            mandal='Toopran',
            district='Medak',
            state='Telangana',
        )
        self.equipment = Equipment.objects.create(
            name='Concurrent Tractor',
            category=EquipmentCategory.TRACTOR,
            hourly_price=Decimal('500.00'),
            owner=self.owner,
            availability_status=AvailabilityStatus.AVAILABLE,
        )

        start = timezone.now() + timedelta(hours=6)
        end = start + timedelta(hours=2)
        self.booking1 = Booking.objects.create(
            equipment=self.equipment,
            farmer=self.farmer1,
            owner=self.owner,
            start_time=start,
            end_time=end,
            duration_hours=Decimal('2.00'),
            billable_hours=2,
            hourly_price_snapshot=Decimal('500.00'),
            total_estimated_cost=Decimal('1000.00'),
            status=BookingStatus.PENDING,
        )
        self.booking2 = Booking.objects.create(
            equipment=self.equipment,
            farmer=self.farmer2,
            owner=self.owner,
            start_time=start + timedelta(minutes=30),
            end_time=end + timedelta(minutes=30),
            duration_hours=Decimal('2.00'),
            billable_hours=2,
            hourly_price_snapshot=Decimal('500.00'),
            total_estimated_cost=Decimal('1000.00'),
            status=BookingStatus.PENDING,
        )

    def test_concurrent_accept_overlapping_bookings_allows_only_one(self):
        barrier = threading.Barrier(2)
        results = []
        lock = threading.Lock()

        def accept_booking(booking_id):
            client = APIClient()
            try:
                client.force_login(self.owner)
                barrier.wait(timeout=15)
                res = client.post(f'/api/equipment/owner/bookings/{booking_id}/accept/')
                with lock:
                    results.append(res.status_code)
            finally:
                connections.close_all()

        t1 = threading.Thread(target=accept_booking, args=(self.booking1.id,))
        t2 = threading.Thread(target=accept_booking, args=(self.booking2.id,))
        t1.start()
        t2.start()
        t1.join(timeout=30)
        t2.join(timeout=30)

        self.assertEqual(len(results), 2)
        self.assertEqual(sorted(results), [status.HTTP_200_OK, status.HTTP_409_CONFLICT])
        accepted_count = Booking.objects.filter(
            equipment=self.equipment,
            status=BookingStatus.ACCEPTED,
        ).count()
        self.assertEqual(accepted_count, 1)
