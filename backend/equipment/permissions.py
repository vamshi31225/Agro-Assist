from rest_framework.permissions import BasePermission
from accounts.models import Role


class IsEquipmentOwnerOnly(BasePermission):
    message = 'Access denied. Equipment Owners only.'

    def has_permission(self, request, view):
        return bool(
            request.user
            and request.user.is_authenticated
            and request.user.role == Role.EQUIPMENT_OWNER
        )

    def has_object_permission(self, request, view, obj):
        return bool(
            self.has_permission(request, view)
            and obj.owner_id == request.user.id
        )


class IsFarmerOnly(BasePermission):
    message = 'Access denied. Farmers only.'

    def has_permission(self, request, view):
        return bool(
            request.user
            and request.user.is_authenticated
            and request.user.role == Role.FARMER
        )
