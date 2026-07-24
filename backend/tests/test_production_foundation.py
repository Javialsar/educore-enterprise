from app.core.permissions import Permission, has_permission
from app.models.entities import User, UserRole


def make_user(role: UserRole) -> User:
    return User(institution_id="i", full_name="Test", email=f"{role.value}@test.local", password_hash="x", role=role)


def test_teacher_has_limited_permissions():
    user = make_user(UserRole.teacher)
    assert has_permission(user, Permission.PLANNING_CREATE)
    assert not has_permission(user, Permission.USERS_MANAGE)
    assert not has_permission(user, Permission.PLANNING_APPROVE)


def test_admin_has_all_permissions():
    user = make_user(UserRole.admin)
    assert all(has_permission(user, permission) for permission in Permission)


def test_production_configuration_rejects_weak_secret(monkeypatch):
    monkeypatch.setenv("ENVIRONMENT", "production")
    monkeypatch.setenv("SECRET_KEY", "weak")
    from app.core.config import Settings
    cfg = Settings()
    try:
        cfg.validate_runtime()
        assert False, "Debe rechazar secretos débiles"
    except RuntimeError:
        assert True
