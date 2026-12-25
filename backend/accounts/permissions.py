from rest_framework.permissions import BasePermission
from .models import Role


class IsFarmerOrAdmin(BasePermission):
    message = 'Access denied. Farmers only.'

    def has_permission(self, request, view):
        return bool(
            request.user
            and request.user.is_authenticated
            and request.user.role in (Role.FARMER, Role.ADMIN)
        )


class IsEquipmentOwnerOrAdmin(BasePermission):
    message = 'Access denied. Equipment Owners only.'

    def has_permission(self, request, view):
        return bool(
            request.user
            and request.user.is_authenticated
            and request.user.role in (Role.EQUIPMENT_OWNER, Role.ADMIN)
        )


class IsStaffOrAdmin(BasePermission):
    message = 'Access denied. Admin or Staff only.'

    def has_permission(self, request, view):
        return bool(
            request.user
            and request.user.is_authenticated
            and request.user.role in (Role.STAFF, Role.ADMIN)
        )


class IsAdminOnly(BasePermission):
    message = 'Access denied. Admin only.'

    def has_permission(self, request, view):
        return bool(
            request.user
            and request.user.is_authenticated
            and request.user.role == Role.ADMIN
        )
