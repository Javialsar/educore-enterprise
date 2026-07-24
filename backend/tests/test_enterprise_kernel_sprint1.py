import json
from app.services.kernel import audit, json_text, REDACTED
from app.models.entities import ConfigurationEntry, KernelAuditEntry, OrganizationStatus, UserSessionStatus


def test_kernel_json_is_stable_and_unicode_safe():
    assert json_text({'área':'Matemática','b':2}) == '{"b": 2, "área": "Matemática"}'


def test_kernel_secret_redaction_constant():
    assert REDACTED == '***REDACTED***'


def test_kernel_enums_are_stable():
    assert OrganizationStatus.active.value == 'active'
    assert UserSessionStatus.revoked.value == 'revoked'


def test_kernel_models_define_tenant_boundaries():
    assert 'institution_id' in ConfigurationEntry.__table__.columns
    assert 'institution_id' in KernelAuditEntry.__table__.columns
    assert ConfigurationEntry.__table__.columns['value_json'].nullable is False
