from django.db import transaction
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import AvailabilityStatus, Booking, BookingStatus, Equipment
from .permissions import IsEquipmentOwnerOnly, IsFarmerOnly
from .serializers import BookingCreateSerializer, calculate_booking_cost, serialize_booking


def _first_error(errors):
    if 'error' in errors:
        val = errors['error']
        return val[0] if isinstance(val, list) else str(val)
    for val in errors.values():
        if isinstance(val, list) and val:
            return str(val[0])
        return str(val)
    return 'Invalid booking request.'


def _has_overlapping_accepted_booking(equipment_id, start_time, end_time, exclude_booking_id=None):
    qs = Booking.objects.filter(
        equipment_id=equipment_id,
        status=BookingStatus.ACCEPTED,
        start_time__lt=end_time,
        end_time__gt=start_time,
    )
    if exclude_booking_id is not None:
        qs = qs.exclude(pk=exclude_booking_id)
    return qs.exists()


class FarmerBookingListCreateView(APIView):
    permission_classes = [IsFarmerOnly]

    def get(self, request):
        bookings = (
            Booking.objects.select_related(
                'equipment',
                'farmer',
                'farmer__profile',
                'owner',
                'owner__profile',
            )
            .filter(farmer=request.user)
            .order_by('-id')
        )
        return Response({'bookings': [serialize_booking(b) for b in bookings]})

    def post(self, request):
        serializer = BookingCreateSerializer(data=request.data)
        if not serializer.is_valid():
            flat = {
                k: (v[0] if isinstance(v, list) else str(v))
                for k, v in serializer.errors.items()
            }
            return Response(
                {'error': _first_error(serializer.errors), 'errors': flat},
                status=status.HTTP_400_BAD_REQUEST,
            )

        data = serializer.validated_data
        equipment_id = data['equipment_id']
        start_time = data['start_time']
        end_time = data['end_time']

        with transaction.atomic():
            try:
                equipment = Equipment.objects.select_for_update().select_related('owner').get(pk=equipment_id)
            except Equipment.DoesNotExist:
                return Response({'error': 'Equipment not found.'}, status=status.HTTP_404_NOT_FOUND)

            if equipment.owner_id == request.user.id:
                return Response(
                    {'error': 'You cannot book your own equipment.'},
                    status=status.HTTP_400_BAD_REQUEST,
                )

            if equipment.availability_status != AvailabilityStatus.AVAILABLE:
                return Response(
                    {'error': 'This equipment is currently unavailable for booking.'},
                    status=status.HTTP_400_BAD_REQUEST,
                )

            if _has_overlapping_accepted_booking(equipment.id, start_time, end_time):
                return Response(
                    {'error': 'This equipment already has an accepted booking for the selected time.'},
                    status=status.HTTP_409_CONFLICT,
                )

            duration_hours, billable_hours, total_cost = calculate_booking_cost(
                start_time, end_time, equipment.hourly_price
            )

            booking = Booking.objects.create(
                equipment=equipment,
                farmer=request.user,
                owner=equipment.owner,
                start_time=start_time,
                end_time=end_time,
                duration_hours=duration_hours,
                billable_hours=billable_hours,
                hourly_price_snapshot=equipment.hourly_price,
                total_estimated_cost=total_cost,
                status=BookingStatus.PENDING,
            )

        booking = Booking.objects.select_related(
            'equipment', 'farmer', 'farmer__profile', 'owner', 'owner__profile'
        ).get(pk=booking.pk)

        return Response(
            {
                'message': 'Booking request submitted successfully.',
                'booking': serialize_booking(booking),
            },
            status=status.HTTP_201_CREATED,
        )


class FarmerBookingDetailView(APIView):
    permission_classes = [IsFarmerOnly]

    def get(self, request, pk):
        booking = get_object_or_404(
            Booking.objects.select_related(
                'equipment', 'farmer', 'farmer__profile', 'owner', 'owner__profile'
            ),
            pk=pk,
        )
        if booking.farmer_id != request.user.id:
            return Response(
                {'error': 'Access denied. You can only view your own bookings.'},
                status=status.HTTP_403_FORBIDDEN,
            )
        return Response({'booking': serialize_booking(booking)})


class FarmerBookingCancelView(APIView):
    permission_classes = [IsFarmerOnly]

    def post(self, request, pk):
        with transaction.atomic():
            booking = get_object_or_404(
                Booking.objects.select_for_update(of=('self',)).select_related(
                    'equipment', 'farmer', 'farmer__profile', 'owner', 'owner__profile'
                ),
                pk=pk,
            )
            if booking.farmer_id != request.user.id:
                return Response(
                    {'error': 'Access denied. You can only cancel your own bookings.'},
                    status=status.HTTP_403_FORBIDDEN,
                )

            if booking.status == BookingStatus.PENDING:
                pass
            elif booking.status == BookingStatus.ACCEPTED:
                if timezone.now() >= booking.end_time:
                    return Response(
                        {'error': 'Cannot cancel an accepted booking after its end time.'},
                        status=status.HTTP_409_CONFLICT,
                    )
            else:
                return Response(
                    {'error': f'Cannot cancel a booking with status "{booking.status}".'},
                    status=status.HTTP_409_CONFLICT,
                )

            booking.status = BookingStatus.CANCELLED
            booking.save(update_fields=['status', 'updated_at'])

        return Response(
            {
                'message': 'Booking cancelled successfully.',
                'booking': serialize_booking(booking),
            }
        )


class OwnerBookingListView(APIView):
    permission_classes = [IsEquipmentOwnerOnly]

    def get(self, request):
        bookings = (
            Booking.objects.select_related(
                'equipment',
                'farmer',
                'farmer__profile',
                'owner',
                'owner__profile',
            )
            .filter(owner=request.user)
            .order_by('-id')
        )
        return Response({'bookings': [serialize_booking(b) for b in bookings]})


class OwnerBookingDetailView(APIView):
    permission_classes = [IsEquipmentOwnerOnly]

    def get(self, request, pk):
        booking = get_object_or_404(
            Booking.objects.select_related(
                'equipment', 'farmer', 'farmer__profile', 'owner', 'owner__profile'
            ),
            pk=pk,
        )
        if booking.owner_id != request.user.id:
            return Response(
                {'error': 'Access denied. You can only view bookings for your equipment.'},
                status=status.HTTP_403_FORBIDDEN,
            )
        return Response({'booking': serialize_booking(booking)})


class OwnerBookingAcceptView(APIView):
    permission_classes = [IsEquipmentOwnerOnly]

    def post(self, request, pk):
        with transaction.atomic():
            booking = get_object_or_404(
                Booking.objects.select_for_update(of=('self',)).select_related(
                    'equipment', 'farmer', 'farmer__profile', 'owner', 'owner__profile'
                ),
                pk=pk,
            )
            if booking.owner_id != request.user.id:
                return Response(
                    {'error': 'Access denied. You can only manage bookings for your equipment.'},
                    status=status.HTTP_403_FORBIDDEN,
                )

            # Lock equipment row to prevent concurrent acceptances for overlapping slots
            Equipment.objects.select_for_update().get(pk=booking.equipment_id)

            if booking.status != BookingStatus.PENDING:
                return Response(
                    {'error': f'Only pending bookings can be accepted (current status: {booking.status}).'},
                    status=status.HTTP_409_CONFLICT,
                )

            if booking.end_time <= timezone.now():
                return Response(
                    {'error': 'Cannot accept a booking whose end time has already passed.'},
                    status=status.HTTP_409_CONFLICT,
                )

            if _has_overlapping_accepted_booking(
                booking.equipment_id,
                booking.start_time,
                booking.end_time,
                exclude_booking_id=booking.id,
            ):
                return Response(
                    {'error': 'Another accepted booking already overlaps this time slot.'},
                    status=status.HTTP_409_CONFLICT,
                )

            booking.status = BookingStatus.ACCEPTED
            booking.save(update_fields=['status', 'updated_at'])

        return Response(
            {
                'message': 'Booking accepted.',
                'booking': serialize_booking(booking),
            }
        )


class OwnerBookingRejectView(APIView):
    permission_classes = [IsEquipmentOwnerOnly]

    def post(self, request, pk):
        with transaction.atomic():
            booking = get_object_or_404(
                Booking.objects.select_for_update(of=('self',)).select_related(
                    'equipment', 'farmer', 'farmer__profile', 'owner', 'owner__profile'
                ),
                pk=pk,
            )
            if booking.owner_id != request.user.id:
                return Response(
                    {'error': 'Access denied. You can only manage bookings for your equipment.'},
                    status=status.HTTP_403_FORBIDDEN,
                )

            if booking.status != BookingStatus.PENDING:
                return Response(
                    {'error': f'Only pending bookings can be rejected (current status: {booking.status}).'},
                    status=status.HTTP_409_CONFLICT,
                )

            booking.status = BookingStatus.REJECTED
            booking.save(update_fields=['status', 'updated_at'])

        return Response(
            {
                'message': 'Booking rejected.',
                'booking': serialize_booking(booking),
            }
        )


class OwnerBookingCompleteView(APIView):
    permission_classes = [IsEquipmentOwnerOnly]

    def post(self, request, pk):
        with transaction.atomic():
            booking = get_object_or_404(
                Booking.objects.select_for_update(of=('self',)).select_related(
                    'equipment', 'farmer', 'farmer__profile', 'owner', 'owner__profile'
                ),
                pk=pk,
            )
            if booking.owner_id != request.user.id:
                return Response(
                    {'error': 'Access denied. You can only manage bookings for your equipment.'},
                    status=status.HTTP_403_FORBIDDEN,
                )

            if booking.status != BookingStatus.ACCEPTED:
                return Response(
                    {'error': f'Only accepted bookings can be marked completed (current status: {booking.status}).'},
                    status=status.HTTP_409_CONFLICT,
                )

            booking.status = BookingStatus.COMPLETED
            booking.save(update_fields=['status', 'updated_at'])

        return Response(
            {
                'message': 'Booking marked as completed.',
                'booking': serialize_booking(booking),
            }
        )
