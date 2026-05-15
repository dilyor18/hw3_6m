from rest_framework import permissions


def is_moderator_or_admin(user):
    return bool(
        user
        and user.is_authenticated
        and (user.is_staff or user.groups.filter(name='moderators').exists())
    )


class IsAuthorCanEdit(permissions.BasePermission):
    def has_object_permission(self, request, view, obj):
        return obj.author == request.user


class IsAuthorOrAdminCanDelete(permissions.BasePermission):
    def has_object_permission(self, request, view, obj):
        return obj.author == request.user or request.user.is_staff


class IsModeratorOrAdminCanPublish(permissions.BasePermission):
    def has_permission(self, request, view):
        return is_moderator_or_admin(request.user)
