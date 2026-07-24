from datetime import datetime, timedelta
from app.core.security import create_access_token, create_refresh_token, decode_token
from app.services.authentication import fingerprint
from app.models.entities import PasswordResetToken, UserSession, UserSessionStatus

def test_access_and_refresh_tokens_have_distinct_types():
    access=create_access_token('user-1','session-1')
    refresh=create_refresh_token('user-1','session-1')
    assert decode_token(access,'access')['sid']=='session-1'
    assert decode_token(refresh,'refresh')['sub']=='user-1'
    assert decode_token(refresh,'access') is None

def test_refresh_fingerprint_is_deterministic_and_not_plaintext():
    assert fingerprint('secret') == fingerprint('secret')
    assert fingerprint('secret') != 'secret'

def test_authentication_models_are_tenant_scoped():
    assert 'institution_id' in UserSession.__table__.columns
    assert 'institution_id' in PasswordResetToken.__table__.columns
    assert UserSessionStatus.revoked.value == 'revoked'
