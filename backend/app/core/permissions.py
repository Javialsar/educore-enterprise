from enum import StrEnum
from fastapi import Depends, HTTPException, status

from app.api.deps import get_current_user
from app.models.entities import User, UserRole


class Permission(StrEnum):
    USERS_MANAGE = "users:manage"
    ORGANIZATIONS_MANAGE = "organizations:manage"
    INSTITUTIONS_MANAGE = "institutions:manage"
    INSTITUTION_CONFIGURE = "institution:configure"
    CURRICULUM_MANAGE = "curriculum:manage"
    PLANNING_CREATE = "planning:create"
    PLANNING_REVIEW = "planning:review"
    PLANNING_APPROVE = "planning:approve"
    REPORTS_VIEW = "reports:view"
    ACADEMIC_MANAGE = "academic:manage"


ROLE_PERMISSIONS: dict[UserRole, set[Permission]] = {
    UserRole.admin: set(Permission),
    UserRole.rector: {
        Permission.USERS_MANAGE, Permission.ORGANIZATIONS_MANAGE, Permission.INSTITUTIONS_MANAGE, Permission.INSTITUTION_CONFIGURE,
        Permission.CURRICULUM_MANAGE, Permission.PLANNING_CREATE,
        Permission.PLANNING_REVIEW, Permission.PLANNING_APPROVE,
        Permission.REPORTS_VIEW, Permission.ACADEMIC_MANAGE,
    },
    UserRole.coordinator: {
        Permission.CURRICULUM_MANAGE, Permission.PLANNING_CREATE,
        Permission.PLANNING_REVIEW, Permission.PLANNING_APPROVE,
        Permission.REPORTS_VIEW, Permission.ACADEMIC_MANAGE,
    },
    UserRole.teacher: {Permission.PLANNING_CREATE, Permission.REPORTS_VIEW},
}


def has_permission(user: User, permission: Permission) -> bool:
    return permission in ROLE_PERMISSIONS.get(user.role, set())


def require_permission(permission: Permission):
    def dependency(user: User = Depends(get_current_user)) -> User:
        if not has_permission(user, permission):
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Permiso insuficiente")
        return user
    return dependency
