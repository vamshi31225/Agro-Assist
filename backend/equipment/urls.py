from django.urls import path
from .booking_views import (
    FarmerBookingCancelView,
    FarmerBookingDetailView,
    FarmerBookingListCreateView,
    OwnerBookingAcceptView,
    OwnerBookingCompleteView,
    OwnerBookingDetailView,
    OwnerBookingListView,
    OwnerBookingRejectView,
)
from .views import (
    EquipmentCreateView,
    EquipmentDetailView,
    FarmerMarketplaceView,
    OwnerEquipmentListView,
)

urlpatterns = [
    path('', EquipmentCreateView.as_view(), name='equipment-create'),
    path('owner/', OwnerEquipmentListView.as_view(), name='equipment-owner-list'),
    path('marketplace/', FarmerMarketplaceView.as_view(), name='equipment-marketplace'),
    path('bookings/', FarmerBookingListCreateView.as_view(), name='farmer-booking-list-create'),
    path('bookings/<int:pk>/', FarmerBookingDetailView.as_view(), name='farmer-booking-detail'),
    path('bookings/<int:pk>/cancel/', FarmerBookingCancelView.as_view(), name='farmer-booking-cancel'),
    path('owner/bookings/', OwnerBookingListView.as_view(), name='owner-booking-list'),
    path('owner/bookings/<int:pk>/', OwnerBookingDetailView.as_view(), name='owner-booking-detail'),
    path('owner/bookings/<int:pk>/accept/', OwnerBookingAcceptView.as_view(), name='owner-booking-accept'),
    path('owner/bookings/<int:pk>/reject/', OwnerBookingRejectView.as_view(), name='owner-booking-reject'),
    path('owner/bookings/<int:pk>/complete/', OwnerBookingCompleteView.as_view(), name='owner-booking-complete'),
    path('<int:pk>/', EquipmentDetailView.as_view(), name='equipment-detail'),
]
