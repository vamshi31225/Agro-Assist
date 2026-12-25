from django.db import transaction
from rest_framework import serializers
from .models import AgroUser, PUBLIC_ROLES, Role, UserProfile
from .validators import clean_text, to_username_key, validate_mobile_number


def serialize_user(user):
    profile = getattr(user, 'profile', None)
    return {
        'id': user.id,
        'fullName': user.full_name,
        'mobileNumber': profile.mobile_number if profile else '',
        'village': profile.village if profile else '',
        'mandal': profile.mandal if profile else '',
        'district': profile.district if profile else '',
        'state': profile.state if profile else '',
        'role': user.role,
        'mustChangePassword': user.must_change_password,
        'createdAt': user.created_at.isoformat() if user.created_at else None,
        'updatedAt': user.updated_at.isoformat() if user.updated_at else None,
    }


class RegisterSerializer(serializers.Serializer):
    fullName = serializers.CharField(required=False, allow_blank=True, default='')
    mobileNumber = serializers.CharField(required=False, allow_blank=True, default='')
    village = serializers.CharField(required=False, allow_blank=True, default='')
    mandal = serializers.CharField(required=False, allow_blank=True, default='')
    district = serializers.CharField(required=False, allow_blank=True, default='')
    state = serializers.CharField(required=False, allow_blank=True, default='')
    role = serializers.CharField(required=False, default=Role.FARMER)
    useMobileAsPassword = serializers.BooleanField(required=False, default=False)
    password = serializers.CharField(required=False, allow_blank=True, default='', write_only=True)

    def validate(self, attrs):
        errors = {}
        full_name = clean_text(attrs.get('fullName', ''))
        village = clean_text(attrs.get('village', ''))
        mandal = clean_text(attrs.get('mandal', ''))
        district = clean_text(attrs.get('district', ''))
        state = clean_text(attrs.get('state', ''))
        role = str(attrs.get('role') or Role.FARMER).strip()
        use_mobile = bool(attrs.get('useMobileAsPassword', False))
        password = attrs.get('password') or ''

        if len(full_name) < 2 or len(full_name) > 80:
            errors['fullName'] = 'Please enter your full name (2 to 80 characters).'

        mobile_ok, mobile_result = validate_mobile_number(attrs.get('mobileNumber', ''))
        if not mobile_ok:
            errors['mobileNumber'] = mobile_result

        if len(village) < 2 or len(village) > 80:
            errors['village'] = 'Please enter your village name.'

        if len(mandal) < 2 or len(mandal) > 80:
            errors['mandal'] = 'Please enter your mandal name.'

        if len(district) < 2 or len(district) > 80:
            errors['district'] = 'Please enter your district name.'

        if len(state) < 2 or len(state) > 80:
            errors['state'] = 'Please enter your state name.'

        if role not in PUBLIC_ROLES:
            errors['role'] = 'Please choose Farmer or Equipment Owner.'

        if use_mobile:
            if mobile_ok:
                password = mobile_result
        elif len(password) < 6:
            errors['password'] = 'Password must be at least 6 characters, or choose to use your mobile number.'

        if errors:
            raise serializers.ValidationError(errors)

        return {
            'full_name': full_name,
            'username_key': to_username_key(full_name),
            'mobile_number': mobile_result,
            'village': village,
            'mandal': mandal,
            'district': district,
            'state': state,
            'role': role,
            'use_mobile': use_mobile,
            'password': password,
        }

    @transaction.atomic
    def create(self, validated_data):
        user = AgroUser.objects.create_user(
            full_name=validated_data['full_name'],
            password=validated_data['password'],
            role=validated_data['role'],
            must_change_password=validated_data['use_mobile'],
        )
        UserProfile.objects.create(
            user=user,
            mobile_number=validated_data['mobile_number'],
            village=validated_data['village'],
            mandal=validated_data['mandal'],
            district=validated_data['district'],
            state=validated_data['state'],
        )
        return user


class ProfileUpdateSerializer(serializers.Serializer):
    village = serializers.CharField(required=False, allow_blank=True)
    mandal = serializers.CharField(required=False, allow_blank=True)
    district = serializers.CharField(required=False, allow_blank=True)
    state = serializers.CharField(required=False, allow_blank=True)

    def validate(self, attrs):
        errors = {}
        cleaned = {}
        labels = {
            'village': 'village',
            'mandal': 'mandal',
            'district': 'district',
            'state': 'state',
        }
        for key, label in labels.items():
            if key in attrs:
                val = clean_text(attrs[key])
                if len(val) < 2 or len(val) > 80:
                    errors[key] = f'Please enter a valid {label} name (2 to 80 characters).'
                else:
                    cleaned[key] = val

        if not cleaned and not errors:
            errors['error'] = 'Please enter at least one field to update.'

        if errors:
            raise serializers.ValidationError(errors)
        return cleaned


class LoginSerializer(serializers.Serializer):
    username = serializers.CharField(required=False, allow_blank=True, default='')
    password = serializers.CharField(required=False, allow_blank=True, default='', write_only=True)

    def validate(self, attrs):
        username = clean_text(attrs.get('username', ''))
        password = attrs.get('password') or ''
        if not username or not password:
            raise serializers.ValidationError({'error': 'Please enter your name and password.'})
        return {
            'username_key': to_username_key(username),
            'password': password,
        }


class ChangePasswordSerializer(serializers.Serializer):
    currentPassword = serializers.CharField(required=False, allow_blank=True, default='', write_only=True)
    newPassword = serializers.CharField(required=False, allow_blank=True, default='', write_only=True)

    def validate(self, attrs):
        current_pw = attrs.get('currentPassword') or ''
        new_pw = attrs.get('newPassword') or ''
        if not current_pw or not new_pw:
            raise serializers.ValidationError({'error': 'Please enter your current password and new password.'})
        if len(new_pw) < 6:
            raise serializers.ValidationError({'error': 'New password must be at least 6 characters.'})
        return {'current_password': current_pw, 'new_password': new_pw}


class AdminCreateUserSerializer(serializers.Serializer):
    fullName = serializers.CharField(required=False, allow_blank=True, default='')
    mobileNumber = serializers.CharField(required=False, allow_blank=True, default='')
    village = serializers.CharField(required=False, allow_blank=True, default='')
    mandal = serializers.CharField(required=False, allow_blank=True, default='')
    district = serializers.CharField(required=False, allow_blank=True, default='')
    state = serializers.CharField(required=False, allow_blank=True, default='')
    role = serializers.CharField(required=False, default=Role.STAFF)
    password = serializers.CharField(required=False, allow_blank=True, default='', write_only=True)

    def validate(self, attrs):
        full_name = clean_text(attrs.get('fullName', ''))
        village = clean_text(attrs.get('village', ''))
        mandal = clean_text(attrs.get('mandal', ''))
        district = clean_text(attrs.get('district', ''))
        state = clean_text(attrs.get('state', ''))
        role = str(attrs.get('role') or '').strip()
        password = attrs.get('password') or ''
        mobile_ok, mobile_result = validate_mobile_number(attrs.get('mobileNumber', ''))

        if len(full_name) < 2 or not mobile_ok or len(village) < 2 or len(district) < 2:
            raise serializers.ValidationError({'error': 'Please fill in all fields with valid details.'})
        if role not in Role.values:
            raise serializers.ValidationError({'error': 'Invalid role selected.'})
        if len(password) < 6:
            raise serializers.ValidationError({'error': 'Password must be at least 6 characters.'})

        return {
            'full_name': full_name,
            'username_key': to_username_key(full_name),
            'mobile_number': mobile_result,
            'village': village,
            'mandal': mandal,
            'district': district,
            'state': state,
            'role': role,
            'password': password,
        }

    @transaction.atomic
    def create(self, validated_data):
        is_staff = validated_data['role'] in (Role.STAFF, Role.ADMIN)
        user = AgroUser.objects.create_user(
            full_name=validated_data['full_name'],
            password=validated_data['password'],
            role=validated_data['role'],
            is_staff=is_staff,
            is_superuser=(validated_data['role'] == Role.ADMIN),
        )
        UserProfile.objects.create(
            user=user,
            mobile_number=validated_data['mobile_number'],
            village=validated_data['village'],
            mandal=validated_data['mandal'],
            district=validated_data['district'],
            state=validated_data['state'],
        )
        return user
