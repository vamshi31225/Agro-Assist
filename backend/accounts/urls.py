from django.urls import path
from .views import (
    AdminUsersView,
    ChangePasswordView,
    CsrfView,
    FarmerDashboardView,
    HealthView,
    LoginView,
    LogoutView,
    MeView,
    OwnerDashboardView,
    RegisterView,
)

urlpatterns = [
    path('health', HealthView.as_view(), name='health'),
    path('auth/csrf', CsrfView.as_view(), name='csrf'),
    path('auth/register', RegisterView.as_view(), name='register'),
    path('auth/login', LoginView.as_view(), name='login'),
    path('auth/logout', LogoutView.as_view(), name='logout'),
    path('auth/me', MeView.as_view(), name='me'),
    path('auth/change-password', ChangePasswordView.as_view(), name='change-password'),
    path('farmer/dashboard', FarmerDashboardView.as_view(), name='farmer-dashboard'),
    path('owner/dashboard', OwnerDashboardView.as_view(), name='owner-dashboard'),
    path('admin/users', AdminUsersView.as_view(), name='admin-users'),
]
