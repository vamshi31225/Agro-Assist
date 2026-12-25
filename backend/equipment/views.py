from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from .distance_service import estimate_distance
from .models import AvailabilityStatus, Equipment
from .permissions import IsEquipmentOwnerOnly, IsFarmerOnly
from .serializers import (
    DISTANCE_LABEL,
    EquipmentWriteSerializer,
    serialize_equipment,
    serialize_marketplace_equipment,
)


def _first_error(errors):
    if 'error' in errors:
        val = errors['error']
        return val[0] if isinstance(val, list) else str(val)
    for val in errors.values():
        if isinstance(val, list) and val:
            return str(val[0])
        return str(val)
    return 'Invalid input.'


class OwnerEquipmentListView(APIView):
    permission_classes = [IsEquipmentOwnerOnly]

    def get(self, request):
        items = (
            Equipment.objects.select_related('owner', 'owner__profile')
            .filter(owner=request.user)
            .order_by('-id')
        )
        return Response({'equipment': [serialize_equipment(item) for item in items]})


class EquipmentCreateView(APIView):
    permission_classes = [IsEquipmentOwnerOnly]

    def post(self, request):
        serializer = EquipmentWriteSerializer(data=request.data)
        if not serializer.is_valid():
            flat = {
                k: (v[0] if isinstance(v, list) else str(v))
                for k, v in serializer.errors.items()
            }
            return Response(
                {'error': _first_error(serializer.errors), 'errors': flat},
                status=status.HTTP_400_BAD_REQUEST,
            )

        equipment = serializer.save(owner=request.user)
        return Response(
            {
                'message': 'Equipment added successfully.',
                'equipment': serialize_equipment(equipment),
            },
            status=status.HTTP_201_CREATED,
        )


class EquipmentDetailView(APIView):
    permission_classes = [IsEquipmentOwnerOnly]

    def _get_owned_object(self, request, pk):
        equipment = get_object_or_404(
            Equipment.objects.select_related('owner', 'owner__profile'),
            pk=pk,
        )
        self.check_object_permissions(request, equipment)
        return equipment

    def get(self, request, pk):
        equipment = self._get_owned_object(request, pk)
        return Response({'equipment': serialize_equipment(equipment)})

    def patch(self, request, pk):
        equipment = self._get_owned_object(request, pk)
        serializer = EquipmentWriteSerializer(instance=equipment, data=request.data, partial=True)
        if not serializer.is_valid():
            flat = {
                k: (v[0] if isinstance(v, list) else str(v))
                for k, v in serializer.errors.items()
            }
            return Response(
                {'error': _first_error(serializer.errors), 'errors': flat},
                status=status.HTTP_400_BAD_REQUEST,
            )

        updated = serializer.save()
        return Response(
            {
                'message': 'Equipment updated successfully.',
                'equipment': serialize_equipment(updated),
            }
        )

    def delete(self, request, pk):
        equipment = self._get_owned_object(request, pk)
        if equipment.has_bookings():
            return Response(
                {'error': 'Cannot delete equipment that already has booking records.'},
                status=status.HTTP_409_CONFLICT,
            )
        equipment.delete()
        return Response({'message': 'Equipment deleted successfully.'})


MAX_MARKETPLACE_DISTANCE_KM = 50.0


def _has_complete_location(profile):
    if not profile:
        return False
    return all(
        bool(str(getattr(profile, field, '') or '').strip())
        for field in ('village', 'mandal', 'district', 'state')
    )


class FarmerMarketplaceView(APIView):
    permission_classes = [IsFarmerOnly]

    def get(self, request):
        farmer_profile = getattr(request.user, 'profile', None)
        if not _has_complete_location(farmer_profile):
            return Response(
                {
                    'error': 'Please complete your Village, Mandal, District, and State in Profile to view nearby equipment.',
                    'code': 'missing_farmer_location',
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        items = (
            Equipment.objects.select_related('owner', 'owner__profile')
            .filter(availability_status=AvailabilityStatus.AVAILABLE)
            .exclude(owner=request.user)
            .order_by('-id')
        )

        nearby = []
        for item in items:
            owner_profile = getattr(item.owner, 'profile', None)
            if not _has_complete_location(owner_profile):
                continue

            dist_result = estimate_distance(farmer_profile, owner_profile)
            if not dist_result.get('ok'):
                continue

            distance_km = dist_result.get('approximate_distance_km')
            if distance_km is None or distance_km > MAX_MARKETPLACE_DISTANCE_KM:
                continue

            nearby.append(serialize_marketplace_equipment(item, dist_result))

        return Response({
            'equipment': nearby,
            'maxDistanceKm': MAX_MARKETPLACE_DISTANCE_KM,
            'distanceLabel': DISTANCE_LABEL,
        })
