from rest_framework import serializers
from accounts.validators import clean_text
from .models import Crop


def serialize_crop_public(crop):
    return {
        'id': crop.id,
        'name': crop.name,
    }


def serialize_crop_admin(crop):
    return {
        'id': crop.id,
        'name': crop.name,
        'isActive': crop.is_active,
        'createdAt': crop.created_at.isoformat() if crop.created_at else None,
        'updatedAt': crop.updated_at.isoformat() if crop.updated_at else None,
    }


class CropWriteSerializer(serializers.Serializer):
    name = serializers.CharField(required=False, allow_blank=True)
    isActive = serializers.BooleanField(required=False)

    def validate(self, attrs):
        is_create = self.instance is None
        errors = {}
        cleaned = {}

        if is_create or 'name' in attrs:
            name = clean_text(attrs.get('name', ''))
            if len(name) < 2 or len(name) > 100:
                errors['name'] = 'Please enter a valid crop name (2 to 100 characters).'
            else:
                dup_qs = Crop.objects.filter(name__iexact=name)
                if self.instance is not None:
                    dup_qs = dup_qs.exclude(pk=self.instance.pk)
                if dup_qs.exists():
                    errors['name'] = 'A crop with this name already exists.'
                else:
                    cleaned['name'] = name

        if 'isActive' in attrs:
            cleaned['is_active'] = attrs['isActive']
        elif is_create:
            cleaned['is_active'] = True

        if errors:
            raise serializers.ValidationError(errors)

        return cleaned

    def create(self, validated_data):
        return Crop.objects.create(**validated_data)

    def update(self, instance, validated_data):
        for field, value in validated_data.items():
            setattr(instance, field, value)
        instance.save()
        return instance
