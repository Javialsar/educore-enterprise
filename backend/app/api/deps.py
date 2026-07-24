from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.security import decode_token
from app.models.entities import User, UserSession, UserSessionStatus

oauth2_scheme=OAuth2PasswordBearer(tokenUrl='/api/v1/auth/login')

def get_current_user(token:str=Depends(oauth2_scheme),db:Session=Depends(get_db))->User:
    payload=decode_token(token,'access')
    user=db.get(User,payload.get('sub')) if payload else None
    if not user or not user.is_active:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED,detail='Credenciales inválidas')
    sid=payload.get('sid')
    if sid:
        session=db.get(UserSession,sid)
        if not session or session.status!=UserSessionStatus.active:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED,detail='Sesión revocada o expirada')
    return user
