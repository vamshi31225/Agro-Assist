from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from .services import get_weather_for_profile


class FarmerWeatherView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        profile = getattr(request.user, 'profile', None)
        result = get_weather_for_profile(profile)
        if not result.get('ok'):
            code = result.get('code')
            http_status = (
                status.HTTP_400_BAD_REQUEST
                if code in ('missing_location', 'location_not_found')
                else status.HTTP_503_SERVICE_UNAVAILABLE
            )
            return Response(
                {'error': result.get('error'), 'code': code},
                status=http_status,
            )
        return Response(result)
