from django.contrib.auth import login, logout, update_session_auth_hash
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import ensure_csrf_cookie
from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import AgroUser, Role, UserProfile
from .permissions import IsAdminOnly, IsEquipmentOwnerOrAdmin, IsFarmerOrAdmin, IsStaffOrAdmin
from .serializers import (
    AdminCreateUserSerializer,
    ChangePasswordSerializer,
    LoginSerializer,
    ProfileUpdateSerializer,
    RegisterSerializer,
    serialize_user,
)


def _extract_first_error(errors):
    if 'error' in errors:
        val = errors['error']
        return val[0] if isinstance(val, list) else str(val)
    for val in errors.values():
        if isinstance(val, list) and val:
            return str(val[0])
        return str(val)
    return 'Invalid input.'


class HealthView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        return Response({'ok': True, 'service': 'agro-assist'})


@method_decorator(ensure_csrf_cookie, name='dispatch')
class CsrfView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        return Response({'ok': True})


class RegisterView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        if not serializer.is_valid():
            flat_errors = {
                k: (v[0] if isinstance(v, list) else str(v))
                for k, v in serializer.errors.items()
            }
            return Response(
                {'error': _extract_first_error(serializer.errors), 'errors': flat_errors},
                status=status.HTTP_400_BAD_REQUEST,
            )

        data = serializer.validated_data
        if AgroUser.objects.filter(username_key=data['username_key']).exists():
            return Response(
                {'error': 'This name is already registered. Please add your surname or village, or login.'},
                status=status.HTTP_409_CONFLICT,
            )

        if UserProfile.objects.filter(mobile_number=data['mobile_number']).exists():
            return Response(
                {'error': 'This mobile number is already registered. Please login.'},
                status=status.HTTP_409_CONFLICT,
            )

        user = serializer.save()
        login(request, user)
        return Response(
            {'message': 'Account created successfully.', 'user': serialize_user(user)},
            status=status.HTTP_201_CREATED,
        )


class LoginView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(
                {'error': _extract_first_error(serializer.errors)},
                status=status.HTTP_400_BAD_REQUEST,
            )

        data = serializer.validated_data
        try:
            user = AgroUser.objects.select_related('profile').get(username_key=data['username_key'])
        except AgroUser.DoesNotExist:
            return Response(
                {'error': 'Wrong name or password. Please try again.'},
                status=status.HTTP_401_UNAUTHORIZED,
            )

        if not user.is_active or not user.check_password(data['password']):
            return Response(
                {'error': 'Wrong name or password. Please try again.'},
                status=status.HTTP_401_UNAUTHORIZED,
            )

        login(request, user)
        return Response({'message': 'Login successful.', 'user': serialize_user(user)})


class LogoutView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        logout(request)
        return Response({'message': 'Logged out.'})


class MeView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response({'user': serialize_user(request.user)})

    def patch(self, request):
        serializer = ProfileUpdateSerializer(data=request.data)
        if not serializer.is_valid():
            flat_errors = {
                k: (v[0] if isinstance(v, list) else str(v))
                for k, v in serializer.errors.items()
            }
            return Response(
                {'error': _extract_first_error(serializer.errors), 'errors': flat_errors},
                status=status.HTTP_400_BAD_REQUEST,
            )

        profile = getattr(request.user, 'profile', None)
        if not profile:
            return Response({'error': 'Profile not found.'}, status=status.HTTP_404_NOT_FOUND)

        for field, value in serializer.validated_data.items():
            setattr(profile, field, value)
        profile.save()

        return Response({'message': 'Profile updated successfully.', 'user': serialize_user(request.user)})

    def put(self, request):
        return self.patch(request)


class ChangePasswordView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = ChangePasswordSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(
                {'error': _extract_first_error(serializer.errors)},
                status=status.HTTP_400_BAD_REQUEST,
            )

        data = serializer.validated_data
        if not request.user.check_password(data['current_password']):
            return Response({'error': 'Current password is wrong.'}, status=status.HTTP_400_BAD_REQUEST)

        request.user.set_password(data['new_password'])
        request.user.must_change_password = False
        request.user.save(update_fields=['password', 'must_change_password', 'updated_at'])
        update_session_auth_hash(request, request.user)

        return Response({'message': 'Password changed successfully.', 'user': serialize_user(request.user)})


class FarmerDashboardView(APIView):
    permission_classes = [IsFarmerOrAdmin]

    def get(self, request):
        profile = getattr(request.user, 'profile', None)
        return Response({
            'role': request.user.role,
            'welcome': f'Welcome, {request.user.full_name}',
            'village': profile.village if profile else '',
            'district': profile.district if profile else '',
        })


class OwnerDashboardView(APIView):
    permission_classes = [IsEquipmentOwnerOrAdmin]

    def get(self, request):
        profile = getattr(request.user, 'profile', None)
        return Response({
            'role': request.user.role,
            'welcome': f'Welcome, {request.user.full_name}',
            'village': profile.village if profile else '',
            'district': profile.district if profile else '',
        })


class AdminUsersView(APIView):
    def get_permissions(self):
        if self.request.method == 'POST':
            return [IsAdminOnly()]
        return [IsStaffOrAdmin()]

    def get(self, request):
        role_filter = request.query_params.get('role')
        qs = AgroUser.objects.select_related('profile').all().order_by('-id')
        if role_filter and role_filter in Role.values:
            qs = qs.filter(role=role_filter)
        return Response({'users': [serialize_user(u) for u in qs]})

    def post(self, request):
        serializer = AdminCreateUserSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(
                {'error': _extract_first_error(serializer.errors)},
                status=status.HTTP_400_BAD_REQUEST,
            )

        data = serializer.validated_data
        if (
            AgroUser.objects.filter(username_key=data['username_key']).exists()
            or UserProfile.objects.filter(mobile_number=data['mobile_number']).exists()
        ):
            return Response(
                {'error': 'Name or mobile number is already registered.'},
                status=status.HTTP_409_CONFLICT,
            )

        user = serializer.save()
        return Response(
            {'message': 'User account created.', 'user': serialize_user(user)},
            status=status.HTTP_201_CREATED,
        )
