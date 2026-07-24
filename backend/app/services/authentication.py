from __future__ import annotations
import hashlib, secrets
from datetime import datetime, timedelta
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.core.security import create_access_token, create_refresh_token, decode_token, hash_password
from app.models.entities import User, UserSession, UserSessionStatus, PasswordResetToken
from app.services.kernel import audit

REFRESH_DAYS = 30
RESET_MINUTES = 30

def fingerprint(value: str) -> str:
    return hashlib.sha256(value.encode()).hexdigest()

def create_session(db: Session, user: User, device: str | None, ip: str | None):
    session = UserSession(institution_id=user.institution_id,user_id=user.id,token_fingerprint=secrets.token_hex(32),device=device,ip_address=ip,status=UserSessionStatus.active,expires_at=datetime.utcnow()+timedelta(days=REFRESH_DAYS))
    db.add(session); db.flush()
    access=create_access_token(user.id,session.id)
    refresh=create_refresh_token(user.id,session.id,60*24*REFRESH_DAYS)
    session.token_fingerprint=fingerprint(refresh)
    audit(db,institution_id=user.institution_id,user_id=user.id,module='kernel.identity',entity_type='UserSession',entity_id=session.id,action='auth.login',after={'device':device,'ip_address':ip})
    return session,access,refresh

def rotate_refresh(db: Session, refresh_token: str):
    payload=decode_token(refresh_token,'refresh')
    if not payload: return None
    session=db.get(UserSession,payload.get('sid'))
    if not session or session.status!=UserSessionStatus.active or session.expires_at<=datetime.utcnow() or session.token_fingerprint!=fingerprint(refresh_token): return None
    user=db.get(User,payload.get('sub'))
    if not user or not user.is_active: return None
    session.status=UserSessionStatus.revoked; session.revoked_at=datetime.utcnow()
    return create_session(db,user,session.device,session.ip_address)

def revoke_session(db: Session, session_id: str, actor: User):
    session=db.get(UserSession,session_id)
    if not session or session.institution_id!=actor.institution_id: return False
    if session.user_id!=actor.id and actor.role.value not in {'admin','rector'}: return False
    session.status=UserSessionStatus.revoked; session.revoked_at=datetime.utcnow()
    audit(db,institution_id=actor.institution_id,user_id=actor.id,module='kernel.identity',entity_type='UserSession',entity_id=session.id,action='auth.logout')
    return True

def issue_reset(db: Session,email: str):
    user=db.scalar(select(User).where(User.email==email))
    if not user: return None
    raw=secrets.token_urlsafe(32)
    item=PasswordResetToken(institution_id=user.institution_id,user_id=user.id,token_hash=fingerprint(raw),expires_at=datetime.utcnow()+timedelta(minutes=RESET_MINUTES))
    db.add(item)
    audit(db,institution_id=user.institution_id,user_id=user.id,module='kernel.identity',entity_type='PasswordResetToken',entity_id=item.id,action='auth.password_reset_requested')
    return raw

def consume_reset(db: Session,token: str,new_password: str):
    item=db.scalar(select(PasswordResetToken).where(PasswordResetToken.token_hash==fingerprint(token),PasswordResetToken.used_at.is_(None)))
    if not item or item.expires_at<=datetime.utcnow(): return False
    user=db.get(User,item.user_id); user.password_hash=hash_password(new_password); item.used_at=datetime.utcnow()
    for s in db.scalars(select(UserSession).where(UserSession.user_id==user.id,UserSession.status==UserSessionStatus.active)):
        s.status=UserSessionStatus.revoked; s.revoked_at=datetime.utcnow()
    audit(db,institution_id=user.institution_id,user_id=user.id,module='kernel.identity',entity_type='User',entity_id=user.id,action='auth.password_reset_completed')
    return True
