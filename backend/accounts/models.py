from django.contrib.auth.models import AbstractBaseUser, BaseUserManager, PermissionsMixin
from django.db import models
from .validators import clean_text, to_username_key


class Role(models.TextChoices):
    FARMER = 'farmer', 'Farmer'
    EQUIPMENT_OWNER = 'equipment_owner', 'Equipment Owner'
    STAFF = 'staff', 'Staff'
    ADMIN = 'admin', 'Admin'


PUBLIC_ROLES = {Role.FARMER, Role.EQUIPMENT_OWNER}


class AgroUserManager(BaseUserManager):
    def create_user(self, full_name, password=None, role=Role.FARMER, **extra_fields):
        cleaned_name = clean_text(full_name)
        if not cleaned_name:
            raise ValueError('Full name is required.')
        username_key = to_username_key(cleaned_name)

        user = self.model(
            full_name=cleaned_name,
            username_key=username_key,
            role=role,
            **extra_fields,
        )
        if password:
            user.set_password(password)
        else:
            user.set_unusable_password()
        user.save(using=self._db)
        return user

    def create_superuser(self, full_name, password=None, **extra_fields):
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)
        return self.create_user(
            full_name=full_name,
            password=password,
            role=Role.ADMIN,
            **extra_fields,
        )


class AgroUser(AbstractBaseUser, PermissionsMixin):
    full_name = models.CharField(max_length=80)
    username_key = models.CharField(max_length=100, unique=True, db_index=True)
    role = models.CharField(max_length=20, choices=Role.choices, default=Role.FARMER)
    must_change_password = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)
    is_staff = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = AgroUserManager()

    USERNAME_FIELD = 'username_key'
    REQUIRED_FIELDS = ['full_name']

    class Meta:
        db_table = 'agro_users'
        ordering = ['-id']

    def __str__(self):
        return f'{self.full_name} ({self.role})'


class UserProfile(models.Model):
    user = models.OneToOneField(
        AgroUser,
        on_delete=models.CASCADE,
        related_name='profile',
    )
    mobile_number = models.CharField(max_length=15, unique=True, db_index=True)
    village = models.CharField(max_length=80)
    mandal = models.CharField(max_length=80, blank=True, default='')
    district = models.CharField(max_length=80)
    state = models.CharField(max_length=80, blank=True, default='')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'agro_user_profiles'

    def __str__(self):
        return f'{self.user.full_name} - {self.mobile_number}'
