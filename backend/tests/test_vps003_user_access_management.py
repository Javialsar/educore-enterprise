from app.models.entities import User, UserInvitation, UserCampusAssignment
from app.core.permissions import Permission, ROLE_PERMISSIONS
from app.models.entities import UserRole


def test_user_profile_has_enterprise_access_fields():
    columns=User.__table__.columns
    for name in ('access_expires_at','job_title','phone'):
        assert name in columns


def test_invitation_is_tenant_scoped_and_token_is_hashed():
    cols=UserInvitation.__table__.columns
    assert 'institution_id' in cols
    assert cols['token_hash'].type.length == 64
    assert cols['accepted_at'].nullable is True


def test_user_campus_assignment_is_unique():
    names={c.name for c in UserCampusAssignment.__table__.constraints}
    assert 'uq_user_campus_assignment' in names


def test_user_management_permission_is_restricted():
    assert Permission.USERS_MANAGE in ROLE_PERMISSIONS[UserRole.admin]
    assert Permission.USERS_MANAGE in ROLE_PERMISSIONS[UserRole.rector]
    assert Permission.USERS_MANAGE not in ROLE_PERMISSIONS[UserRole.teacher]
