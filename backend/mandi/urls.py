from django.urls import path
from .views import (
    AdminCropDetailView,
    AdminCropListCreateView,
    FarmerCropListView,
    FarmerMandiPricesView,
)

urlpatterns = [
    path('crops/', FarmerCropListView.as_view(), name='mandi-crop-list'),
    path('prices/', FarmerMandiPricesView.as_view(), name='mandi-price-list'),
    path('admin/crops/', AdminCropListCreateView.as_view(), name='mandi-admin-crop-list-create'),
    path('admin/crops/<int:pk>/', AdminCropDetailView.as_view(), name='mandi-admin-crop-detail'),
]
