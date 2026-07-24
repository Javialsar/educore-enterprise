from app.core.security import create_access_token, decode_access_token, hash_password, verify_password
def test_password_hash_and_token():
    hashed=hash_password('ClaveSegura123')
    assert hashed!='ClaveSegura123' and verify_password('ClaveSegura123',hashed)
    token=create_access_token('user-1'); assert decode_access_token(token)=='user-1'
