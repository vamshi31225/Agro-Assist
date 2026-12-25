from django.db import IntegrityError
from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.permissions import IsAdminOnly
from .models import Crop
from .serializers import (
    CropWriteSerializer,
    serialize_crop_admin,
    serialize_crop_public,
)
from .services import get_mandi_prices_for_profile


def _first_error(errors):
    if 'error' in errors:
        val = errors['error']
        return val[0] if isinstance(val, list) else str(val)
    for val in errors.values():
        if isinstance(val, list) and val:
            return str(val[0])
        return str(val)
    return 'Invalid input.'


def _flat_errors(errors):
    return {
        k: (v[0] if isinstance(v, list) else str(v))
        for k, v in errors.items()
    }


class FarmerCropListView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        crops = Crop.objects.filter(is_active=True).order_by('name', 'id')
        return Response({'crops': [serialize_crop_public(c) for c in crops]})


class FarmerMandiPricesView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        profile = getattr(request.user, 'profile', None)
        result = get_mandi_prices_for_profile(profile)
        if not result.get('ok'):
            return Response(
                {'error': result.get('error'), 'code': result.get('code')},
                status=result.get('status_code', status.HTTP_503_SERVICE_UNAVAILABLE),
            )
        payload = {k: v for k, v in result.items() if k != 'ok'}
        return Response(payload)


class AdminCropListCreateView(APIView):
    permission_classes = [IsAdminOnly]

    def get(self, request):
        crops = Crop.objects.all().order_by('name', 'id')
        return Response({'crops': [serialize_crop_admin(c) for c in crops]})

    def post(self, request):
        serializer = CropWriteSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(
                {
                    'error': _first_error(serializer.errors),
                    'errors': _flat_errors(serializer.errors),
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            crop = serializer.save()
        except IntegrityError:
            msg = 'A crop with this name already exists.'
            return Response(
                {'error': msg, 'errors': {'name': msg}},
                status=status.HTTP_400_BAD_REQUEST,
            )

        return Response(
            {
                'message': 'Crop added successfully.',
                'crop': serialize_crop_admin(crop),
            },
            status=status.HTTP_201_CREATED,
        )


class AdminCropDetailView(APIView):
    permission_classes = [IsAdminOnly]

    def get(self, request, pk):
        crop = get_object_or_404(Crop, pk=pk)
        return Response({'crop': serialize_crop_admin(crop)})

    def patch(self, request, pk):
        crop = get_object_or_404(Crop, pk=pk)
        serializer = CropWriteSerializer(instance=crop, data=request.data, partial=True)
        if not serializer.is_valid():
            return Response(
                {
                    'error': _first_error(serializer.errors),
                    'errors': _flat_errors(serializer.errors),
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            updated = serializer.save()
        except IntegrityError:
            msg = 'A crop with this name already exists.'
            return Response(
                {'error': msg, 'errors': {'name': msg}},
                status=status.HTTP_400_BAD_REQUEST,
            )

        return Response(
            {
                'message': 'Crop updated successfully.',
                'crop': serialize_crop_admin(updated),
            }
        )

    def delete(self, request, pk):
        crop = get_object_or_404(Crop, pk=pk)
        crop.delete()
        return Response({'message': 'Crop deleted successfully.'})
