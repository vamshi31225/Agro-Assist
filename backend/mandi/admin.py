from django.contrib import admin
from .models import Crop, MandiPriceRecord


@admin.register(Crop)
class CropAdmin(admin.ModelAdmin):
    list_display = ('name', 'is_active', 'created_at', 'updated_at')
    list_filter = ('is_active',)
    search_fields = ('name',)


@admin.register(MandiPriceRecord)
class MandiPriceRecordAdmin(admin.ModelAdmin):
    list_display = ('commodity', 'market', 'district', 'state', 'modal_price', 'price_date', 'fetched_at')
    list_filter = ('state', 'district', 'price_date')
    search_fields = ('commodity', 'market', 'district', 'state')
