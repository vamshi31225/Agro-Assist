from urllib.parse import urlparse
from rest_framework import serializers
from accounts.validators import clean_text
from .models import GovernmentSupport, SupportCategory


def _is_valid_http_url(value):
    parsed = urlparse(value)
    return parsed.scheme in ('http', 'https') and bool(parsed.netloc)


def serialize_gov_support_public(entry):
    return {
        'id': entry.id,
        'name': entry.name,
        'category': entry.category,
        'shortDescription': entry.short_description,
        'eligibility': entry.eligibility,
        'howToApply': entry.how_to_apply,
        'requiredDocuments': entry.required_documents or [],
        'officialSourceUrl': entry.official_source_url,
        'officialApplicationUrl': entry.official_application_url,
        'lastVerifiedDate': entry.last_verified_date.isoformat() if entry.last_verified_date else None,
    }


def serialize_gov_support_admin(entry):
    data = serialize_gov_support_public(entry)
    data.update({
        'isActive': entry.is_active,
        'createdBy': entry.created_by.full_name if entry.created_by else None,
        'createdAt': entry.created_at.isoformat() if entry.created_at else None,
        'updatedAt': entry.updated_at.isoformat() if entry.updated_at else None,
    })
    return data


class GovernmentSupportWriteSerializer(serializers.Serializer):
    name = serializers.CharField(required=False, allow_blank=True)
    category = serializers.CharField(required=False, allow_blank=True)
    shortDescription = serializers.CharField(required=False, allow_blank=True)
    eligibility = serializers.CharField(required=False, allow_blank=True)
    howToApply = serializers.CharField(required=False, allow_blank=True)
    requiredDocuments = serializers.ListField(
        child=serializers.CharField(allow_blank=True),
        required=False,
    )
    officialSourceUrl = serializers.CharField(required=False, allow_blank=True)
    officialApplicationUrl = serializers.CharField(required=False, allow_blank=True)
    lastVerifiedDate = serializers.DateField(required=False)
    isActive = serializers.BooleanField(required=False)

    def validate(self, attrs):
        is_create = self.instance is None
        errors = {}
        cleaned = {}

        if is_create or 'name' in attrs:
            name = clean_text(attrs.get('name', ''))
            if len(name) < 2 or len(name) > 160:
                errors['name'] = 'Please enter a valid name (2 to 160 characters).'
            else:
                cleaned['name'] = name

        if is_create or 'category' in attrs:
            cat = str(attrs.get('category', '')).strip().lower()
            if cat not in SupportCategory.values:
                errors['category'] = 'Category must be schemes, loans, or subsidies.'
            else:
                cleaned['category'] = cat

        for api_key, model_key, label in [
            ('shortDescription', 'short_description', 'short description'),
            ('eligibility', 'eligibility', 'eligibility'),
            ('howToApply', 'how_to_apply', 'how to apply instructions'),
        ]:
            if is_create or api_key in attrs:
                val = str(attrs.get(api_key, '')).strip()
                if len(val) < 3:
                    errors[api_key] = f'Please enter {label}.'
                else:
                    cleaned[model_key] = val

        if is_create or 'requiredDocuments' in attrs:
            raw_docs = attrs.get('requiredDocuments')
            if not isinstance(raw_docs, list):
                errors['requiredDocuments'] = 'Required documents must be a list.'
            else:
                docs = [clean_text(d) for d in raw_docs if clean_text(d)]
                if len(docs) == 0:
                    errors['requiredDocuments'] = 'Please add at least one required document.'
                else:
                    cleaned['required_documents'] = docs

        if is_create or 'officialSourceUrl' in attrs:
            src_url = str(attrs.get('officialSourceUrl', '')).strip()
            if not _is_valid_http_url(src_url):
                errors['officialSourceUrl'] = 'Please enter a valid official source URL starting with http:// or https://.'
            else:
                cleaned['official_source_url'] = src_url

        if 'officialApplicationUrl' in attrs:
            app_url = str(attrs.get('officialApplicationUrl', '')).strip()
            if app_url and not _is_valid_http_url(app_url):
                errors['officialApplicationUrl'] = 'Official application URL must start with http:// or https://.'
            else:
                cleaned['official_application_url'] = app_url
        elif is_create:
            cleaned['official_application_url'] = ''

        if is_create or 'lastVerifiedDate' in attrs:
            if 'lastVerifiedDate' not in attrs or attrs.get('lastVerifiedDate') is None:
                errors['lastVerifiedDate'] = 'Please enter the last verified date.'
            else:
                cleaned['last_verified_date'] = attrs['lastVerifiedDate']

        if 'isActive' in attrs:
            cleaned['is_active'] = bool(attrs['isActive'])
        elif is_create:
            cleaned['is_active'] = True

        if not is_create and not cleaned and not errors:
            errors['error'] = 'Please provide at least one field to update.'

        if errors:
            raise serializers.ValidationError(errors)

        return cleaned

    def create(self, validated_data):
        return GovernmentSupport.objects.create(**validated_data)

    def update(self, instance, validated_data):
        for field, value in validated_data.items():
            setattr(instance, field, value)
        instance.save()
        return instance
