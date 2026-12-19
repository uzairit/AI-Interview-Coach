from datetime import timedelta

from fastapi import APIRouter, Header, HTTPException
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.security import (
    hash_password,
    hash_session_token,
    new_session_token,
    utcnow,
    verify_password,
)
from app.db.session import SessionLocal
from app.models.account import Account, AccountSession
from app.schemas.auth import AccountCreate, LoginRequest


router = APIRouter(prefix="/auth", tags=["authentication"])
SESSION_LIFETIME = timedelta(days=30)
DUMMY_PASSWORD_HASH = hash_password("not-a-real-password", salt=b"\0" * 16)


def _create_session(db: Session, account: Account) -> dict:
    token = new_session_token()
    session = AccountSession(
        account_id=account.id,
        token_hash=hash_session_token(token),
        expires_at=utcnow() + SESSION_LIFETIME,
    )
    db.add(session)
    db.commit()
    return {
        "token": token,
        "account": {"id": account.id, "name": account.name, "email": account.email},
    }


@router.post("/signup", status_code=201)
def signup(payload: AccountCreate):
    db = SessionLocal()
    try:
        account = Account(
            name=payload.name.strip(),
            email=payload.email.strip().casefold(),
            password_hash=hash_password(payload.password),
        )
        if not 2 <= len(account.name) <= 80:
            raise HTTPException(status_code=422, detail="Name must be 2–80 characters.")
        db.add(account)
        db.flush()
        result = _create_session(db, account)
        return result
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="An account with this email already exists.")
    finally:
        db.close()


@router.post("/login")
def login(payload: LoginRequest):
    db = SessionLocal()
    try:
        account = db.query(Account).filter(
            Account.email == payload.email.strip().casefold()
        ).first()
        stored_hash = account.password_hash if account else DUMMY_PASSWORD_HASH
        password_matches = verify_password(payload.password, stored_hash)
        if not account or not password_matches:
            raise HTTPException(status_code=401, detail="Email or password is incorrect.")
        return _create_session(db, account)
    finally:
        db.close()


def _account_for_token(db: Session, authorization: str | None) -> Account:
    scheme, _, token = (authorization or "").partition(" ")
    if scheme.lower() != "bearer" or not token:
        raise HTTPException(status_code=401, detail="Please sign in to continue.")

    session = db.query(AccountSession).filter(
        AccountSession.token_hash == hash_session_token(token),
        AccountSession.expires_at > utcnow(),
    ).first()
    if not session:
        raise HTTPException(status_code=401, detail="Your sign-in has expired. Please sign in again.")
    account = db.query(Account).filter(Account.id == session.account_id).first()
    if not account:
        raise HTTPException(status_code=401, detail="Your account could not be found.")
    return account


@router.get("/me")
def current_account(authorization: str | None = Header(default=None)):
    db = SessionLocal()
    try:
        account = _account_for_token(db, authorization)
        return {"account": {"id": account.id, "name": account.name, "email": account.email}}
    finally:
        db.close()


@router.post("/logout")
def logout(authorization: str | None = Header(default=None)):
    db = SessionLocal()
    try:
        account = _account_for_token(db, authorization)
        _, _, token = (authorization or "").partition(" ")
        session = db.query(AccountSession).filter(
            AccountSession.account_id == account.id,
            AccountSession.token_hash == hash_session_token(token),
        ).first()
        if session:
            db.delete(session)
            db.commit()
        return {"status": "signed_out"}
    finally:
        db.close()
