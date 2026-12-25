from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.permissions import IsAdminOnly
from .models import GovernmentSupport, SupportCategory
from .serializers import (
    GovernmentSupportWriteSerializer,
    serialize_gov_support_admin,
    serialize_gov_support_public,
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


class FarmerGovSupportListView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        qs = GovernmentSupport.objects.filter(is_active=True).order_by('-id')
        category = str(request.query_params.get('category', '')).strip().lower()
        search = str(request.query_params.get('search', '')).strip()

        if category:
            if category not in SupportCategory.values:
                return Response(
                    {'error': 'Invalid category. Choose schemes, loans, or subsidies.'},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            qs = qs.filter(category=category)

        if search:
            qs = qs.filter(name__icontains=search)

        return Response({'entries': [serialize_gov_support_public(e) for e in qs]})


class FarmerGovSupportDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        entry = get_object_or_404(GovernmentSupport, pk=pk, is_active=True)
        return Response({'entry': serialize_gov_support_public(entry)})


class AdminGovSupportListCreateView(APIView):
    permission_classes = [IsAdminOnly]

    def get(self, request):
        qs = GovernmentSupport.objects.select_related('created_by').all().order_by('-id')
        category = str(request.query_params.get('category', '')).strip().lower()
        search = str(request.query_params.get('search', '')).strip()

        if category and category in SupportCategory.values:
            qs = qs.filter(category=category)
        if search:
            qs = qs.filter(name__icontains=search)

        return Response({'entries': [serialize_gov_support_admin(e) for e in qs]})

    def post(self, request):
        serializer = GovernmentSupportWriteSerializer(data=request.data)
        if not serializer.is_valid():
            flat = {
                k: (v[0] if isinstance(v, list) else str(v))
                for k, v in serializer.errors.items()
            }
            return Response(
                {'error': _first_error(serializer.errors), 'errors': flat},
                status=status.HTTP_400_BAD_REQUEST,
            )

        entry = serializer.save(created_by=request.user)
        return Response(
            {
                'message': 'Government support entry created successfully.',
                'entry': serialize_gov_support_admin(entry),
            },
            status=status.HTTP_201_CREATED,
        )


class AdminGovSupportDetailView(APIView):
    permission_classes = [IsAdminOnly]

    def get(self, request, pk):
        entry = get_object_or_404(
            GovernmentSupport.objects.select_related('created_by'),
            pk=pk,
        )
        return Response({'entry': serialize_gov_support_admin(entry)})

    def patch(self, request, pk):
        entry = get_object_or_404(
            GovernmentSupport.objects.select_related('created_by'),
            pk=pk,
        )
        serializer = GovernmentSupportWriteSerializer(instance=entry, data=request.data, partial=True)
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
                'message': 'Government support entry updated successfully.',
                'entry': serialize_gov_support_admin(updated),
            }
        )

    def delete(self, request, pk):
        entry = get_object_or_404(GovernmentSupport, pk=pk)
        entry.delete()
        return Response({'message': 'Government support entry deleted successfully.'})
