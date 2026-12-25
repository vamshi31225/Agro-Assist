from decimal import Decimal
from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models


class EquipmentCategory(models.TextChoices):
    TRACTOR = 'tractor', 'Tractor'
    HARVESTER = 'harvester', 'Harvester'
    PLOUGH = 'plough', 'Plough'
    SEEDER = 'seeder', 'Seeder'
    SPRAYER = 'sprayer', 'Sprayer'
    ROTAVATOR = 'rotavator', 'Rotavator'
    THRESHER = 'thresher', 'Thresher'
    OTHER = 'other', 'Other'


class AvailabilityStatus(models.TextChoices):
    AVAILABLE = 'available', 'Available'
    UNAVAILABLE = 'unavailable', 'Unavailable'


class Equipment(models.Model):
    name = models.CharField(max_length=100)
    category = models.CharField(max_length=30, choices=EquipmentCategory.choices)
    hourly_price = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.01'))],
    )
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='equipment_items',
    )
    availability_status = models.CharField(
        max_length=20,
        choices=AvailabilityStatus.choices,
        default=AvailabilityStatus.AVAILABLE,
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'agro_equipment'
        ordering = ['-id']
        indexes = [
            models.Index(fields=['owner', 'availability_status']),
            models.Index(fields=['category']),
        ]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(hourly_price__gt=0),
                name='equipment_hourly_price_gt_0',
            ),
        ]

    def has_bookings(self):
        """Booking-safety hook for Stage 2.6: prevents deleting equipment with booking records."""
        bookings_rel = getattr(self, 'bookings', None)
        return bool(bookings_rel is not None and bookings_rel.exists())

    def __str__(self):
        return f'{self.name} ({self.category}) - INR {self.hourly_price}/hr'


class BookingStatus(models.TextChoices):
    PENDING = 'pending', 'Pending'
    ACCEPTED = 'accepted', 'Accepted'
    REJECTED = 'rejected', 'Rejected'
    CANCELLED = 'cancelled', 'Cancelled'
    COMPLETED = 'completed', 'Completed'


class Booking(models.Model):
    equipment = models.ForeignKey(
        Equipment,
        on_delete=models.PROTECT,
        related_name='bookings',
    )
    farmer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='farmer_bookings',
    )
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='owner_bookings',
    )
    start_time = models.DateTimeField()
    end_time = models.DateTimeField()
    duration_hours = models.DecimalField(max_digits=8, decimal_places=2)
    billable_hours = models.PositiveIntegerField()
    hourly_price_snapshot = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.01'))],
    )
    total_estimated_cost = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.01'))],
    )
    status = models.CharField(
        max_length=20,
        choices=BookingStatus.choices,
        default=BookingStatus.PENDING,
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'agro_bookings'
        ordering = ['-id']
        indexes = [
            models.Index(fields=['equipment', 'status', 'start_time', 'end_time']),
            models.Index(fields=['farmer', 'status']),
            models.Index(fields=['owner', 'status']),
        ]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(end_time__gt=models.F('start_time')),
                name='booking_end_after_start',
            ),
            models.CheckConstraint(
                condition=models.Q(billable_hours__gte=1),
                name='booking_billable_hours_gte_1',
            ),
            models.CheckConstraint(
                condition=models.Q(hourly_price_snapshot__gt=0),
                name='booking_price_gt_0',
            ),
            models.CheckConstraint(
                condition=models.Q(total_estimated_cost__gt=0),
                name='booking_total_gt_0',
            ),
        ]

    def __str__(self):
        return f'Booking #{self.id} - {self.equipment.name} ({self.status})'
