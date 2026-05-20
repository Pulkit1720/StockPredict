import pytest
from sqlmodel import Session, select

from app.auth import create_access_token, decode_access_token, hash_password, verify_password
from app.models.user import User


def test_password_hash_roundtrip():
    hashed = hash_password("secret-pass-123")
    assert verify_password("secret-pass-123", hashed)
    assert not verify_password("wrong", hashed)


def test_jwt_encode_decode():
    token = create_access_token({"sub": "42", "username": "alice", "email": "a@b.com"})
    payload = decode_access_token(token)
    assert payload is not None
    assert payload["id"] == 42
    assert payload["username"] == "alice"
    assert payload["email"] == "a@b.com"


def test_jwt_invalid_token():
    assert decode_access_token("not-a-token") is None


def test_user_unique_username(session: Session):
    u1 = User(username="bob", email="bob@example.com", hashed_password=hash_password("password1"))
    session.add(u1)
    session.commit()

    u2 = User(username="bob", email="bob2@example.com", hashed_password=hash_password("password2"))
    session.add(u2)
    with pytest.raises(Exception):  # noqa: B017
        session.commit()

    session.rollback()
    assert session.exec(select(User).where(User.username == "bob")).first() is not None
