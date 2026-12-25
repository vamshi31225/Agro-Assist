from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/', include('accounts.urls')),
    path('api/equipment/', include('equipment.urls')),
    path('api/gov-support/', include('gov_support.urls')),
    path('api/weather/', include('weather.urls')),
    path('api/mandi/', include('mandi.urls')),
]
