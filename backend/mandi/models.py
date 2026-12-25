from django.db import models
from django.db.models.functions import Lower
from accounts.validators import clean_text


class Crop(models.Model):
    name = models.CharField(max_length=100)
    is_active = models.BooleanField(default=True, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'agro_mandi_crops'
        ordering = ['name', 'id']
        constraints = [
            models.UniqueConstraint(
                Lower('name'),
                name='unique_mandi_crop_name_ci',
            ),
        ]

    def save(self, *args, **kwargs):
        self.name = clean_text(self.name)
        super().save(*args, **kwargs)

    def __str__(self):
        return f'{self.name} ({"Active" if self.is_active else "Inactive"})'


class MandiPriceRecord(models.Model):
    state = models.CharField(max_length=100, db_index=True)
    district = models.CharField(max_length=100, db_index=True)
    market = models.CharField(max_length=160)
    commodity = models.CharField(max_length=160)
    variety = models.CharField(max_length=120, blank=True, default='')
    grade = models.CharField(max_length=120, blank=True, default='')
    min_price = models.DecimalField(max_digits=12, decimal_places=2)
    max_price = models.DecimalField(max_digits=12, decimal_places=2)
    modal_price = models.DecimalField(max_digits=12, decimal_places=2)
    unit = models.CharField(max_length=32, default='₹/quintal')
    price_date = models.DateField(db_index=True)
    source = models.CharField(max_length=120, default='api.dharun.dev (Agmarknet via data.gov.in)')
    fetched_at = models.DateTimeField()

    class Meta:
        db_table = 'agro_mandi_price_records'
        ordering = ['-price_date', 'commodity', 'market', 'id']
        indexes = [
            models.Index(fields=['state', 'district', 'price_date']),
        ]
        constraints = [
            models.UniqueConstraint(
                Lower('state'),
                Lower('district'),
                Lower('market'),
                Lower('commodity'),
                Lower('variety'),
                Lower('grade'),
                'price_date',
                name='unique_mandi_price_record_ci',
            ),
        ]

    def __str__(self):
        return f'{self.commodity} - {self.market} ({self.district}, {self.state}) [{self.price_date}]'
