"""Business logic for user authentication."""

from datetime import datetime, timedelta, timezone

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from sqlalchemy import delete, func, select

from app.config import get_settings
from app.models import User, UserSession
from app.schemas.auth import UserRegister, UserLogin
from app.security import (
    hash_password,
    verify_password,
    generate_session_token,
    hash_session_token,
)

DUMMY_PASSWORD_HASH = hash_password(generate_session_token())


class EmailAlreadyRegisteredError(Exception):
    """Raised when an email address is already registered."""


def register_user(db: Session, data: UserRegister) -> User:
    """Create and persist a new user account."""

    user = User(
        first_name=data.first_name,
        last_name=data.last_name,
        email=str(data.email).lower(),
        password_hash=hash_password(
            data.password.get_secret_value()
        ),
    )

    db.add(user)

    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()

        if exc.orig.diag.constraint_name == "uq_users_email_ci":
            raise EmailAlreadyRegisteredError from exc

        raise

    db.refresh(user)

    return user


class InvalidCredentialsError(Exception):
    """Raised when authentication fails."""


def authenticate_user(db: Session, data: UserLogin) -> User:
    """Verify user credentials."""

    user = db.scalar(
        select(User).where(
            func.lower(User.email) == str(data.email).lower()
        )
    )

    password_hash = (
        user.password_hash
        if user is not None
        else DUMMY_PASSWORD_HASH
    )

    password_valid = verify_password(
        data.password.get_secret_value(),
        password_hash,
    )

    if user is None or not password_valid or not user.is_active:
        raise InvalidCredentialsError

    return user


def create_user_session(db: Session, user: User) -> str:
    """Create a user session and return its original token."""

    settings = get_settings()
    token = generate_session_token()
    now = datetime.now(timezone.utc)

    session = UserSession(
        user_id=user.id,
        token_hash=hash_session_token(token),
        created_at=now,
        last_activity_at=now,
        expires_at=now + timedelta(
            seconds=settings.session_max_age_seconds
        ),
    )

    db.add(session)
    db.commit()

    return token

class InvalidSessionError(Exception):
    """Raised when a user session is missing or invalid."""


def get_user_from_session(db: Session, token: str) -> User:
    """Validate a session and return its associated user."""

    settings = get_settings()
    token_hash = hash_session_token(token)

    session = db.scalar(
        select(UserSession).where(
            UserSession.token_hash == token_hash
        )
    )

    if session is None:
        raise InvalidSessionError

    now = datetime.now(timezone.utc)

    if now >= session.expires_at:
        raise InvalidSessionError

    idle_timeout = timedelta(
        seconds=settings.session_idle_timeout_seconds
    )

    if now - session.last_activity_at >= idle_timeout:
        raise InvalidSessionError

    user = db.get(User, session.user_id)

    if user is None or not user.is_active:
        raise InvalidSessionError

    session.last_activity_at = now
    db.commit()

    return user

def revoke_user_session(db: Session, token: str) -> None:
    """Revoke a user session by its token."""

    db.execute(
        delete(UserSession).where(
            UserSession.token_hash == hash_session_token(token)
        )
    )

    db.commit()