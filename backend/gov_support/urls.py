from django.urls import path
from .views import (
    AdminGovSupportDetailView,
    AdminGovSupportListCreateView,
    FarmerGovSupportDetailView,
    FarmerGovSupportListView,
)

urlpatterns = [
    path('', FarmerGovSupportListView.as_view(), name='gov-support-list'),
    path('<int:pk>/', FarmerGovSupportDetailView.as_view(), name='gov-support-detail'),
    path('admin/', AdminGovSupportListCreateView.as_view(), name='gov-support-admin-list-create'),
    path('admin/<int:pk>/', AdminGovSupportDetailView.as_view(), name='gov-support-admin-detail'),
]
