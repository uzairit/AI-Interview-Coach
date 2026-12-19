import pytest
from fastapi import HTTPException
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.api.routes import auth
from app.db.session import Base
from app.schemas.auth import AccountCreate, LoginRequest


@pytest.fixture
def auth_database(monkeypatch):
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    monkeypatch.setattr(auth, "SessionLocal", sessionmaker(bind=engine, expire_on_commit=False))
    yield
    Base.metadata.drop_all(bind=engine)
    engine.dispose()


def test_signup_and_login_require_matching_credentials(auth_database):
    signup = auth.signup(AccountCreate(
        name="Jamie Candidate",
        email=" Jamie@Example.com ",
        password="a-strong-password",
    ))

    assert signup["account"]["email"] == "jamie@example.com"
    assert auth.current_account(f"Bearer {signup['token']}")["account"]["id"] == signup["account"]["id"]

    with pytest.raises(HTTPException) as error:
        auth.login(LoginRequest(email="jamie@example.com", password="incorrect-password"))
    assert error.value.status_code == 401
    with pytest.raises(HTTPException) as error:
        auth.login(LoginRequest(email="missing@example.com", password="incorrect-password"))
    assert error.value.status_code == 401

    login = auth.login(LoginRequest(email="JAMIE@example.com", password="a-strong-password"))
    assert login["account"]["id"] == signup["account"]["id"]


def test_signup_rejects_duplicate_email_and_logout_revokes_session(auth_database):
    payload = AccountCreate(name="Jamie Candidate", email="jamie@example.com", password="a-strong-password")
    auth.signup(payload)
    with pytest.raises(HTTPException) as error:
        auth.signup(payload.model_copy(update={"email": "JAMIE@example.com"}))
    assert error.value.status_code == 409

    login = auth.login(LoginRequest(email="jamie@example.com", password="a-strong-password"))
    auth.logout(f"Bearer {login['token']}")
    with pytest.raises(HTTPException) as error:
        auth.current_account(f"Bearer {login['token']}")
    assert error.value.status_code == 401
