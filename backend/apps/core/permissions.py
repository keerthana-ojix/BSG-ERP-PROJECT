from functools import wraps
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied

from apps.accounts.models import UserRole


def role_required(*allowed_roles):
    def decorator(view_func):
        @login_required
        @wraps(view_func)
        def _wrapped(request, *args, **kwargs):
            user = request.user
            if user.is_superuser or user.role in allowed_roles:
                return view_func(request, *args, **kwargs)
            raise PermissionDenied('You do not have permission to access this page.')
        return _wrapped
    return decorator


def admin_role_required(view_func):
    return role_required(
        UserRole.STATE_ADMIN,
        UserRole.DISTRICT_ASSOC,
        UserRole.LOCAL_ASSOC,
        UserRole.SCHOOL,
    )(view_func)


def state_admin_required(view_func):
    return role_required(UserRole.STATE_ADMIN)(view_func)


def scope_queryset(qs, user, *, district_field=None, local_field=None, school_field=None, member_field=None):
    if user.is_superuser or user.role == UserRole.STATE_ADMIN:
        return qs
    if user.role == UserRole.DISTRICT_ASSOC:
        if not user.district_association_id or not district_field:
            return qs.none()
        return qs.filter(**{district_field: user.district_association_id})
    if user.role == UserRole.LOCAL_ASSOC:
        if not user.local_association_id or not local_field:
            return qs.none()
        return qs.filter(**{local_field: user.local_association_id})
    if user.role == UserRole.SCHOOL:
        if not user.school_id or not school_field:
            return qs.none()
        return qs.filter(**{school_field: user.school_id})
    if user.role == UserRole.MEMBER:
        if not member_field or not hasattr(user, 'member_profile'):
            return qs.none()
        return qs.filter(**{member_field: user.member_profile.pk})
    return qs.none()
