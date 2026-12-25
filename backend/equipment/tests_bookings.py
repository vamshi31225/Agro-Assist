from datetime import timedelta
from decimal import Decimal
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APITestCase

from accounts.models import AgroUser, Role, UserProfile
from equipment.models import AvailabilityStatus, Booking, BookingStatus, Equipment, EquipmentCategory


class EquipmentBookingAPITests(APITestCase):
    @classmethod
    def setUpTestData(cls):
        cls.farmer1 = AgroUser.objects.create_user(
            full_name='Ramesh Farmer',
            password='FarmerPass1',
            role=Role.FARMER,
        )
        UserProfile.objects.create(
            user=cls.farmer1,
            mobile_number='9876511111',
            village='Narsapur',
            mandal='Narsapur',
            district='Medak',
            state='Telangana',
        )

        cls.farmer2 = AgroUser.objects.create_user(
            full_name='Suresh Farmer',
            password='FarmerPass2',
            role=Role.FARMER,
        )
        UserProfile.objects.create(
            user=cls.farmer2,
            mobile_number='9876511112',
            village='Toopran',
            mandal='Toopran',
            district='Medak',
            state='Telangana',
        )

        cls.owner1 = AgroUser.objects.create_user(
            full_name='Mahesh Owner',
            password='OwnerPass1',
            role=Role.EQUIPMENT_OWNER,
        )
        UserProfile.objects.create(
            user=cls.owner1,
            mobile_number='9876501001',
            village='Siddipet',
            mandal='Siddipet Urban',
            district='Siddipet',
            state='Telangana',
        )

        cls.owner2 = AgroUser.objects.create_user(
            full_name='Raju Owner',
            password='OwnerPass2',
            role=Role.EQUIPMENT_OWNER,
        )
        UserProfile.objects.create(
            user=cls.owner2,
            mobile_number='9876501002',
            village='Gajwel',
            mandal='Gajwel',
            district='Siddipet',
            state='Telangana',
        )

        cls.eq_available = Equipment.objects.create(
            name='Mahindra 575 Tractor',
            category=EquipmentCategory.TRACTOR,
            hourly_price=Decimal('500.00'),
            owner=cls.owner1,
            availability_status=AvailabilityStatus.AVAILABLE,
        )
        cls.eq_unavailable = Equipment.objects.create(
            name='Unavailable Harvester',
            category=EquipmentCategory.HARVESTER,
            hourly_price=Decimal('1000.00'),
            owner=cls.owner1,
            availability_status=AvailabilityStatus.UNAVAILABLE,
        )
        cls.eq_farmer_own = Equipment.objects.create(
            name='Farmer Own Plough',
            category=EquipmentCategory.PLOUGH,
            hourly_price=Decimal('300.00'),
            owner=cls.farmer1,
            availability_status=AvailabilityStatus.AVAILABLE,
        )

    def _login(self, username, password):
        res = self.client.post(
            '/api/auth/login',
            {'username': username, 'password': password},
            format='json',
        )
        self.assertEqual(res.status_code, status.HTTP_200_OK)

    def test_booking_creation_duration_billable_hours_cost_and_price_snapshot(self):
        self._login('Ramesh Farmer', 'FarmerPass1')
        start = timezone.now() + timedelta(hours=2)
        end = start + timedelta(hours=2, minutes=20)

        res = self.client.post(
            '/api/equipment/bookings/',
            {
                'equipmentId': self.eq_available.id,
                'startTime': start.isoformat(),
                'endTime': end.isoformat(),
            },
            format='json',
        )
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        booking = res.data['booking']
        self.assertEqual(booking['status'], BookingStatus.PENDING)
        self.assertEqual(booking['durationHours'], '2.33')
        self.assertEqual(booking['billableHours'], 3)
        self.assertEqual(booking['hourlyPriceSnapshot'], '500.00')
        self.assertEqual(booking['totalEstimatedCost'], '1500.00')

        # Update equipment hourly price; existing booking snapshot must not change
        self.eq_available.hourly_price = Decimal('800.00')
        self.eq_available.save(update_fields=['hourly_price'])

        detail = self.client.get(f"/api/equipment/bookings/{booking['id']}/")
        self.assertEqual(detail.status_code, status.HTTP_200_OK)
        self.assertEqual(detail.data['booking']['hourlyPriceSnapshot'], '500.00')
        self.assertEqual(detail.data['booking']['totalEstimatedCost'], '1500.00')

        # Another farmer cannot access this booking
        self.client.post('/api/auth/logout')
        self._login('Suresh Farmer', 'FarmerPass2')
        self.assertEqual(
            self.client.get(f"/api/equipment/bookings/{booking['id']}/").status_code,
            status.HTTP_403_FORBIDDEN,
        )

    def test_booking_validation_rules(self):
        self._login('Ramesh Farmer', 'FarmerPass1')
        now = timezone.now()

        # Past start time rejected
        past_res = self.client.post(
            '/api/equipment/bookings/',
            {
                'equipmentId': self.eq_available.id,
                'startTime': (now - timedelta(hours=1)).isoformat(),
                'endTime': (now + timedelta(hours=1)).isoformat(),
            },
            format='json',
        )
        self.assertEqual(past_res.status_code, status.HTTP_400_BAD_REQUEST)

        # End time <= start time rejected
        bad_end = self.client.post(
            '/api/equipment/bookings/',
            {
                'equipmentId': self.eq_available.id,
                'startTime': (now + timedelta(hours=3)).isoformat(),
                'endTime': (now + timedelta(hours=2)).isoformat(),
            },
            format='json',
        )
        self.assertEqual(bad_end.status_code, status.HTTP_400_BAD_REQUEST)

        # Unavailable equipment rejected
        unavail_res = self.client.post(
            '/api/equipment/bookings/',
            {
                'equipmentId': self.eq_unavailable.id,
                'startTime': (now + timedelta(hours=2)).isoformat(),
                'endTime': (now + timedelta(hours=4)).isoformat(),
            },
            format='json',
        )
        self.assertEqual(unavail_res.status_code, status.HTTP_400_BAD_REQUEST)

        # Booking own equipment rejected
        own_res = self.client.post(
            '/api/equipment/bookings/',
            {
                'equipmentId': self.eq_farmer_own.id,
                'startTime': (now + timedelta(hours=2)).isoformat(),
                'endTime': (now + timedelta(hours=4)).isoformat(),
            },
            format='json',
        )
        self.assertEqual(own_res.status_code, status.HTTP_400_BAD_REQUEST)

    def test_owner_accept_reject_complete_and_overlap_protection(self):
        start = timezone.now() + timedelta(hours=5)
        end = start + timedelta(hours=2)

        # Two farmers submit overlapping Pending bookings
        self._login('Ramesh Farmer', 'FarmerPass1')
        b1 = self.client.post(
            '/api/equipment/bookings/',
            {'equipmentId': self.eq_available.id, 'startTime': start.isoformat(), 'endTime': end.isoformat()},
            format='json',
        ).data['booking']

        self.client.post('/api/auth/logout')
        self._login('Suresh Farmer', 'FarmerPass2')
        b2 = self.client.post(
            '/api/equipment/bookings/',
            {
                'equipmentId': self.eq_available.id,
                'startTime': (start + timedelta(minutes=30)).isoformat(),
                'endTime': (end + timedelta(minutes=30)).isoformat(),
            },
            format='json',
        ).data['booking']

        # Owner2 cannot view or manage Owner1's bookings
        self.client.post('/api/auth/logout')
        self._login('Raju Owner', 'OwnerPass2')
        self.assertEqual(len(self.client.get('/api/equipment/owner/bookings/').data['bookings']), 0)
        self.assertEqual(
            self.client.post(f"/api/equipment/owner/bookings/{b1['id']}/accept/").status_code,
            status.HTTP_403_FORBIDDEN,
        )

        # Owner1 accepts b1
        self.client.post('/api/auth/logout')
        self._login('Mahesh Owner', 'OwnerPass1')
        acc1 = self.client.post(f"/api/equipment/owner/bookings/{b1['id']}/accept/")
        self.assertEqual(acc1.status_code, status.HTTP_200_OK)
        self.assertEqual(acc1.data['booking']['status'], BookingStatus.ACCEPTED)

        # Accepting b1 again fails
        self.assertEqual(
            self.client.post(f"/api/equipment/owner/bookings/{b1['id']}/accept/").status_code,
            status.HTTP_409_CONFLICT,
        )

        # Accepting overlapping b2 fails with 409 Conflict
        acc2 = self.client.post(f"/api/equipment/owner/bookings/{b2['id']}/accept/")
        self.assertEqual(acc2.status_code, status.HTTP_409_CONFLICT)

        # Owner1 rejects b2
        rej2 = self.client.post(f"/api/equipment/owner/bookings/{b2['id']}/reject/")
        self.assertEqual(rej2.status_code, status.HTTP_200_OK)
        self.assertEqual(rej2.data['booking']['status'], BookingStatus.REJECTED)

        # Rejected booking cannot be accepted
        self.assertEqual(
            self.client.post(f"/api/equipment/owner/bookings/{b2['id']}/accept/").status_code,
            status.HTTP_409_CONFLICT,
        )

        # Owner1 cannot delete equipment that has bookings (Stage 2.2 + 2.6 protection)
        self.assertEqual(
            self.client.delete(f"/api/equipment/{self.eq_available.id}/").status_code,
            status.HTTP_409_CONFLICT,
        )

        # Owner1 marks accepted b1 as Completed
        comp = self.client.post(f"/api/equipment/owner/bookings/{b1['id']}/complete/")
        self.assertEqual(comp.status_code, status.HTTP_200_OK)
        self.assertEqual(comp.data['booking']['status'], BookingStatus.COMPLETED)

        # New overlapping booking during accepted slot is blocked while Accepted
        self.client.post('/api/auth/logout')
        self._login('Ramesh Farmer', 'FarmerPass1')
        b3 = self.client.post(
            '/api/equipment/bookings/',
            {
                'equipmentId': self.eq_available.id,
                'startTime': (start + timedelta(hours=10)).isoformat(),
                'endTime': (start + timedelta(hours=12)).isoformat(),
            },
            format='json',
        ).data['booking']

        self.client.post('/api/auth/logout')
        self._login('Mahesh Owner', 'OwnerPass1')
        self.assertEqual(
            self.client.post(f"/api/equipment/owner/bookings/{b3['id']}/accept/").status_code,
            status.HTTP_200_OK,
        )

        self.client.post('/api/auth/logout')
        self._login('Suresh Farmer', 'FarmerPass2')
        overlap_create = self.client.post(
            '/api/equipment/bookings/',
            {
                'equipmentId': self.eq_available.id,
                'startTime': (start + timedelta(hours=10)).isoformat(),
                'endTime': (start + timedelta(hours=12)).isoformat(),
            },
            format='json',
        )
        self.assertEqual(overlap_create.status_code, status.HTTP_409_CONFLICT)

    def test_farmer_cancellation_rules(self):
        start = timezone.now() + timedelta(hours=4)
        end = start + timedelta(hours=2)

        self._login('Ramesh Farmer', 'FarmerPass1')
        pending_b = self.client.post(
            '/api/equipment/bookings/',
            {'equipmentId': self.eq_available.id, 'startTime': start.isoformat(), 'endTime': end.isoformat()},
            format='json',
        ).data['booking']

        # Farmer cancels Pending booking
        cancel_res = self.client.post(f"/api/equipment/bookings/{pending_b['id']}/cancel/")
        self.assertEqual(cancel_res.status_code, status.HTTP_200_OK)
        self.assertEqual(cancel_res.data['booking']['status'], BookingStatus.CANCELLED)

        # Cannot cancel an already Cancelled booking
        self.assertEqual(
            self.client.post(f"/api/equipment/bookings/{pending_b['id']}/cancel/").status_code,
            status.HTTP_409_CONFLICT,
        )

        # Accepted booking after end_time cannot be cancelled
        past_accepted = Booking.objects.create(
            equipment=self.eq_available,
            farmer=self.farmer1,
            owner=self.owner1,
            start_time=timezone.now() - timedelta(hours=4),
            end_time=timezone.now() - timedelta(hours=1),
            duration_hours=Decimal('3.00'),
            billable_hours=3,
            hourly_price_snapshot=Decimal('500.00'),
            total_estimated_cost=Decimal('1500.00'),
            status=BookingStatus.ACCEPTED,
        )
        self.assertEqual(
            self.client.post(f"/api/equipment/bookings/{past_accepted.id}/cancel/").status_code,
            status.HTTP_409_CONFLICT,
        )
