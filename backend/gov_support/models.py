from django.conf import settings
from django.db import models


class SupportCategory(models.TextChoices):
    SCHEMES = 'schemes', 'Schemes'
    LOANS = 'loans', 'Loans'
    SUBSIDIES = 'subsidies', 'Subsidies'


class GovernmentSupport(models.Model):
    name = models.CharField(max_length=160)
    category = models.CharField(
        max_length=20,
        choices=SupportCategory.choices,
        db_index=True,
    )
    short_description = models.TextField()
    eligibility = models.TextField()
    how_to_apply = models.TextField()
    required_documents = models.JSONField(default=list)
    official_source_url = models.URLField(max_length=500)
    official_application_url = models.URLField(max_length=500, blank=True, default='')
    last_verified_date = models.DateField()
    is_active = models.BooleanField(default=True, db_index=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='gov_support_entries',
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'agro_government_support'
        ordering = ['-id']
        indexes = [
            models.Index(fields=['category', 'is_active']),
        ]

    def __str__(self):
        return f'{self.name} ({self.category})'
