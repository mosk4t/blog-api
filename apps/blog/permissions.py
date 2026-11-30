"""Object permissions for posts."""

from rest_framework.permissions import SAFE_METHODS, BasePermission

class IsAuthorOrStaffDelete(BasePermission):
    """Read: everyone. Change: the author. Delete: the author or staff."""

    def has_object_permission(self, request, view, obj) -> bool:
        if request.method in SAFE_METHODS:
            return True
        if obj.author_id == request.user.pk:
            return True
        return request.method == "DELETE" and request.user.is_staff