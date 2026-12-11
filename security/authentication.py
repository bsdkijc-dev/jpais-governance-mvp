"""Local authentication with Argon2id password hashing."""
from datetime import datetime, timezone
from typing import Optional

from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError, VerificationError
from sqlalchemy.orm import Session, joinedload

from database.models import User
from security.audit import record_audit

_ph = PasswordHasher()


def hash_password(plain_password: str) -> str:
    if not plain_password or len(plain_password) < 8:
        raise ValueError("Password must be at least 8 characters long.")
    return _ph.hash(plain_password)


def verify_password(plain_password: str, password_hash: str) -> bool:
    if not plain_password or not password_hash:
        return False
    try:
        return _ph.verify(password_hash, plain_password)
    except (VerifyMismatchError, VerificationError):
        return False


def authenticate_user(session: Session, username: str, password: str) -> Optional[dict]:
    """Authenticate an active user and return a safe session user dict, or None."""
    user = (
        session.query(User)
        .options(joinedload(User.role), joinedload(User.division))
        .filter(User.username == username.strip())
        .first()
    )
    if not user:
        record_audit(
            session,
            user_id=None,
            action="LOGIN_FAILED",
            entity_type="User",
            entity_id=username,
            new_value="Unknown username",
            result="DENIED",
        )
        return None

    if not user.active:
        record_audit(
            session,
            user_id=user.id,
            action="LOGIN_FAILED",
            entity_type="User",
            entity_id=str(user.id),
            new_value="Inactive account",
            result="DENIED",
        )
        return None

    if not verify_password(password, user.password_hash):
        record_audit(
            session,
            user_id=user.id,
            action="LOGIN_FAILED",
            entity_type="User",
            entity_id=str(user.id),
            new_value="Invalid password",
            result="DENIED",
        )
        return None

    user.last_login = datetime.now(timezone.utc)
    record_audit(
        session,
        user_id=user.id,
        action="LOGIN_SUCCESS",
        entity_type="User",
        entity_id=str(user.id),
        new_value=f"role={user.role.role_code}",
        result="SUCCESS",
    )
    return {
        "id": user.id,
        "username": user.username,
        "full_name": user.full_name,
        "role_id": user.role_id,
        "role_code": user.role.role_code,
        "role_name": user.role.role_name,
        "division_id": user.division_id,
        "division_code": user.division.division_code if user.division else None,
        "active": user.active,
    }


def set_user_active_status(session: Session, actor_user_id: int, target_user_id: int, active: bool) -> User:
    user = session.query(User).filter(User.id == target_user_id).first()
    if not user:
        raise ValueError("Target user not found.")
    old_val = f"active={user.active}"
    user.active = active
    record_audit(
        session,
        user_id=actor_user_id,
        action="USER_STATUS_UPDATED",
        entity_type="User",
        entity_id=str(user.id),
        old_value=old_val,
        new_value=f"active={active}",
        result="SUCCESS",
    )
    return user
