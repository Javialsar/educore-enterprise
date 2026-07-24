from app.models.entities import Institution, InstitutionContact, InstitutionStatus
from app.core.permissions import Permission, ROLE_PERMISSIONS
from app.models.entities import UserRole


def test_institution_model_contains_enterprise_management_fields():
    columns = Institution.__table__.columns
    for name in ('organization_id','code','legal_name','tax_identifier','timezone','country_pack','status','updated_at'):
        assert name in columns


def test_institution_contact_is_tenant_scoped():
    assert 'institution_id' in InstitutionContact.__table__.columns
    assert InstitutionContact.__table__.columns['full_name'].nullable is False


def test_institution_status_lifecycle_is_stable():
    assert {x.value for x in InstitutionStatus} == {'active','suspended','archived'}


def test_management_permissions_are_restricted_to_leadership():
    assert Permission.INSTITUTIONS_MANAGE in ROLE_PERMISSIONS[UserRole.admin]
    assert Permission.INSTITUTIONS_MANAGE in ROLE_PERMISSIONS[UserRole.rector]
    assert Permission.INSTITUTIONS_MANAGE not in ROLE_PERMISSIONS[UserRole.teacher]
