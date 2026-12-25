from decimal import Decimal, InvalidOperation, ROUND_CEILING, ROUND_HALF_UP
from django.utils import timezone
from rest_framework import serializers
from accounts.validators import clean_text
from .models import AvailabilityStatus, Booking, Equipment, EquipmentCategory


def serialize_equipment(equipment):
    owner = equipment.owner
    profile = getattr(owner, 'profile', None)
    return {
        'id': equipment.id,
        'name': equipment.name,
        'category': equipment.category,
        'hourlyPrice': str(equipment.hourly_price),
        'availabilityStatus': equipment.availability_status,
        'ownerId': owner.id,
        'ownerName': owner.full_name,
        'location': {
            'village': profile.village if profile else '',
            'mandal': profile.mandal if profile else '',
            'district': profile.district if profile else '',
            'state': profile.state if profile else '',
        },
        'createdAt': equipment.created_at.isoformat() if equipment.created_at else None,
        'updatedAt': equipment.updated_at.isoformat() if equipment.updated_at else None,
    }


class EquipmentWriteSerializer(serializers.Serializer):
    name = serializers.CharField(required=False, allow_blank=True)
    category = serializers.CharField(required=False, allow_blank=True)
    hourlyPrice = serializers.CharField(required=False, allow_blank=True)
    availabilityStatus = serializers.CharField(required=False, allow_blank=True)

    def validate(self, attrs):
        is_create = self.instance is None
        errors = {}
        cleaned = {}

        if is_create or 'name' in attrs:
            name = clean_text(attrs.get('name', ''))
            if len(name) < 2 or len(name) > 100:
                errors['name'] = 'Please enter a valid equipment name (2 to 100 characters).'
            else:
                cleaned['name'] = name

        if is_create or 'category' in attrs:
            category = str(attrs.get('category') or '').strip().lower()
            if category not in EquipmentCategory.values:
                errors['category'] = (
                    f"Invalid category. Choose from: {', '.join(EquipmentCategory.values)}."
                )
            else:
                cleaned['category'] = category

        if is_create or 'hourlyPrice' in attrs:
            raw_price = attrs.get('hourlyPrice', '')
            try:
                price = Decimal(str(raw_price).strip())
                if not price.is_finite() or price <= Decimal('0'):
                    errors['hourlyPrice'] = 'Hourly rental price must be greater than 0.'
                else:
                    cleaned['hourly_price'] = price.quantize(Decimal('0.01'))
            except (InvalidOperation, ValueError):
                errors['hourlyPrice'] = 'Please enter a valid hourly rental price.'

        if 'availabilityStatus' in attrs:
            status_val = str(attrs.get('availabilityStatus') or '').strip().lower()
            if status_val not in AvailabilityStatus.values:
                errors['availabilityStatus'] = "Availability must be 'available' or 'unavailable'."
            else:
                cleaned['availability_status'] = status_val
        elif is_create:
            cleaned['availability_status'] = AvailabilityStatus.AVAILABLE

        if not is_create and not cleaned and not errors:
            errors['error'] = 'Please provide at least one field to update.'

        if errors:
            raise serializers.ValidationError(errors)

        return cleaned

    def create(self, validated_data):
        return Equipment.objects.create(**validated_data)

    def update(self, instance, validated_data):
        for field, value in validated_data.items():
            setattr(instance, field, value)
        instance.save()
        return instance


DISTANCE_LABEL = 'AI-estimated approximate distance – not verified road distance.'


def serialize_marketplace_equipment(equipment, distance_result):
    owner = equipment.owner
    profile = getattr(owner, 'profile', None)
    return {
        'id': equipment.id,
        'name': equipment.name,
        'category': equipment.category,
        'hourlyPrice': str(equipment.hourly_price),
        'availabilityStatus': equipment.availability_status,
        'ownerName': owner.full_name,
        'ownerVillage': profile.village if profile else '',
        'ownerMandal': profile.mandal if profile else '',
        'ownerDistrict': profile.district if profile else '',
        'ownerState': profile.state if profile else '',
        'approximateDistanceKm': distance_result['approximate_distance_km'],
        'distanceLabel': DISTANCE_LABEL,
    }


def calculate_booking_cost(start_time, end_time, hourly_price):
    total_seconds = Decimal(str((end_time - start_time).total_seconds()))
    exact_hours = total_seconds / Decimal('3600')
    duration_hours = exact_hours.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
    billable_hours = int(exact_hours.to_integral_value(rounding=ROUND_CEILING))
    total_cost = (Decimal(billable_hours) * hourly_price).quantize(Decimal('0.01'))
    return duration_hours, billable_hours, total_cost


def serialize_booking(booking):
    farmer_profile = getattr(booking.farmer, 'profile', None)
    owner_profile = getattr(booking.owner, 'profile', None)
    return {
        'id': booking.id,
        'equipmentId': booking.equipment_id,
        'equipmentName': booking.equipment.name,
        'equipmentCategory': booking.equipment.category,
        'farmerName': booking.farmer.full_name,
        'farmerLocation': {
            'village': farmer_profile.village if farmer_profile else '',
            'mandal': farmer_profile.mandal if farmer_profile else '',
            'district': farmer_profile.district if farmer_profile else '',
            'state': farmer_profile.state if farmer_profile else '',
        },
        'ownerName': booking.owner.full_name,
        'ownerLocation': {
            'village': owner_profile.village if owner_profile else '',
            'mandal': owner_profile.mandal if owner_profile else '',
            'district': owner_profile.district if owner_profile else '',
            'state': owner_profile.state if owner_profile else '',
        },
        'startTime': booking.start_time.isoformat(),
        'endTime': booking.end_time.isoformat(),
        'durationHours': str(booking.duration_hours),
        'billableHours': booking.billable_hours,
        'hourlyPriceSnapshot': str(booking.hourly_price_snapshot),
        'totalEstimatedCost': str(booking.total_estimated_cost),
        'status': booking.status,
        'createdAt': booking.created_at.isoformat() if booking.created_at else None,
        'updatedAt': booking.updated_at.isoformat() if booking.updated_at else None,
    }


class BookingCreateSerializer(serializers.Serializer):
    equipmentId = serializers.IntegerField(min_value=1)
    startTime = serializers.DateTimeField()
    endTime = serializers.DateTimeField()

    def validate(self, attrs):
        start_time = attrs['startTime']
        end_time = attrs['endTime']
        if timezone.is_naive(start_time):
            start_time = timezone.make_aware(start_time, timezone.get_current_timezone())
        if timezone.is_naive(end_time):
            end_time = timezone.make_aware(end_time, timezone.get_current_timezone())

        now = timezone.now()
        if start_time <= now:
            raise serializers.ValidationError({'startTime': 'Start date and time must be in the future.'})
        if end_time <= start_time:
            raise serializers.ValidationError({'endTime': 'End date and time must be after start date and time.'})

        return {
            'equipment_id': attrs['equipmentId'],
            'start_time': start_time,
            'end_time': end_time,
        }
