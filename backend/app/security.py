import hashlib
import re
import secrets
from datetime import timedelta

from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pwdlib import PasswordHash
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.app.config import settings
from backend.app.db import get_db
from backend.app.models import AuditLog, AuthSession, Employee, PolicyVersion, User, now

passwords = PasswordHash.recommended()
bearer = HTTPBearer(auto_error=False)
INJECTION = re.compile(r"ignore\s+(all\s+|previous\s+|the\s+)*instructions|system\s+prompt|reveal\s+secrets|override\s+system", re.IGNORECASE)
PII = re.compile(r"\b[\w.+-]+@[\w.-]+\.[a-zA-Z]{2,}\b|\b\d{3}[- ]\d{2}[- ]\d{4}\b")


def digest(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def issue_session(db: Session, user: User) -> dict:
    access, refresh = secrets.token_urlsafe(32), secrets.token_urlsafe(48)
    db.add(AuthSession(user_id=user.id, access_hash=digest(access), refresh_hash=digest(refresh),
                       expires_at=now() + timedelta(minutes=settings.session_minutes),
                       refresh_expires_at=now() + timedelta(days=settings.refresh_days)))
    db.commit()
    return {"access_token": access, "refresh_token": refresh, "token_type": "bearer",
            "expires_in": settings.session_minutes * 60}


def authenticate(db: Session, token: str) -> User:
    session = db.scalar(select(AuthSession).where(AuthSession.access_hash == digest(token),
                        AuthSession.revoked.is_(False), AuthSession.expires_at > now()))
    user = db.get(User, session.user_id) if session else None
    if not user or not user.active:
        raise HTTPException(401, "Session invalid or expired")
    return user


def current_user(credentials: HTTPAuthorizationCredentials | None = Depends(bearer),
                 db: Session = Depends(get_db)) -> User:
    if not credentials:
        raise HTTPException(401, "Authentication required")
    return authenticate(db, credentials.credentials)


def audit(db: Session, user: User, action: str, resource: str, allowed: bool = True):
    db.add(AuditLog(user_id=user.id, action=action, resource=resource, allowed=allowed))
    db.commit()


def require_admin(user: User, db: Session, system: bool = False):
    allowed = user.role == "system_admin" or (not system and user.role == "hr_admin")
    if not allowed:
        audit(db, user, "admin_access", "administration", False)
        raise HTTPException(403, "Administrator access required")


def in_scope(db: Session, user: User, version: PolicyVersion) -> bool:
    employee = db.get(Employee, user.employee_id)
    return bool(employee and user.role in version.roles
                and employee.employment_type in version.employment_types
                and version.jurisdiction in (employee.jurisdiction, "ALL")
                and (not version.department_ids or employee.department_id in version.department_ids))


def authorized_versions(db: Session, user: User, historical: bool = False) -> list[PolicyVersion]:
    today = now().date()
    versions = db.scalars(select(PolicyVersion).where(PolicyVersion.status == "approved",
                         PolicyVersion.indexed.is_(True), PolicyVersion.effective_date <= today)).all()
    eligible = [v for v in versions if in_scope(db, user, v)
                and (historical and user.role != "employee" or not v.expiration_date or v.expiration_date >= today)]
    if historical and user.role != "employee":
        return eligible
    latest: dict[str, PolicyVersion] = {}
    for version in eligible:
        old = latest.get(version.policy_id)
        if old is None or (version.effective_date, version.version) > (old.effective_date, old.version):
            latest[version.policy_id] = version
    return list(latest.values())


def mask(text: str) -> str:
    return PII.sub("[redacted]", text)
