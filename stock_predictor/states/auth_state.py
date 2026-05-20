"""Authentication state: login, registration, JWT cookie, route guards."""

from __future__ import annotations

from typing import Any, Dict

import reflex as rx
from sqlmodel import Session, select

from app.auth import create_access_token, decode_access_token, hash_password, verify_password
from app.models.db import engine, init_db
from app.models.user import User
from app.services.portfolio_access import get_user_portfolio


class AuthState(rx.State):
    current_user: Dict[str, Any] = {}
    auth_token: str = rx.Cookie(name="sp_token", path="/", max_age=60 * 60 * 24 * 7)

    @rx.var(cache=True)
    def is_authenticated(self) -> bool:
        return bool(self.current_user.get("id"))

    @rx.var(cache=True)
    def current_user_id(self) -> int:
        uid = self.current_user.get("id")
        return int(uid) if uid else 0

    @rx.var(cache=True)
    def current_username(self) -> str:
        return str(self.current_user.get("username") or "")

    def _restore_from_token(self) -> None:
        payload = decode_access_token(self.auth_token)
        if payload:
            self.current_user = payload

    def _issue_session(self, user: User) -> None:
        self.current_user = {
            "id": user.id,
            "username": user.username,
            "email": user.email,
        }
        self.auth_token = create_access_token(
            {
                "sub": str(user.id),
                "username": user.username,
                "email": user.email,
            }
        )

    async def require_auth(self):
        if not self.is_authenticated:
            self._restore_from_token()
        if not self.is_authenticated:
            return rx.redirect("/login")

    async def redirect_if_authed(self):
        if not self.is_authenticated:
            self._restore_from_token()
        if self.is_authenticated:
            return rx.redirect("/")

    async def login(self, form_data: dict):
        username = (form_data.get("username") or "").strip()
        password = form_data.get("password") or ""
        if not username or not password:
            yield rx.toast.error("Username and password are required")
            return

        init_db()
        with Session(engine) as session:
            user = session.exec(select(User).where(User.username == username)).first()
            if not user or not verify_password(password, user.hashed_password):
                yield rx.toast.error("Invalid username or password")
                return
            get_user_portfolio(session, user.id)
            self._issue_session(user)

        yield rx.toast.success(f"Welcome back, {username}")
        yield rx.redirect("/")

    async def register(self, form_data: dict):
        username = (form_data.get("username") or "").strip()
        email = (form_data.get("email") or "").strip().lower()
        password = form_data.get("password") or ""
        confirm = form_data.get("confirm_password") or ""

        if not username or not email or not password:
            yield rx.toast.error("All fields are required")
            return
        if len(password) < 8:
            yield rx.toast.error("Password must be at least 8 characters")
            return
        if password != confirm:
            yield rx.toast.error("Passwords do not match")
            return

        init_db()
        with Session(engine) as session:
            if session.exec(select(User).where(User.username == username)).first():
                yield rx.toast.error("Username already taken")
                return
            if session.exec(select(User).where(User.email == email)).first():
                yield rx.toast.error("Email already registered")
                return

            user = User(
                username=username,
                email=email,
                hashed_password=hash_password(password),
            )
            session.add(user)
            session.commit()
            session.refresh(user)
            get_user_portfolio(session, user.id)
            self._issue_session(user)

        yield rx.toast.success("Account created")
        yield rx.redirect("/")

    def logout(self):
        self.current_user = {}
        self.auth_token = ""
        return rx.redirect("/login")
