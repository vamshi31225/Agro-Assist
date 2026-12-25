from django.urls import path
from .views import FarmerWeatherView

urlpatterns = [
    path('', FarmerWeatherView.as_view(), name='weather-forecast'),
]
