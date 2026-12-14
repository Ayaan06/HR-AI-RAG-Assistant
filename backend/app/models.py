from datetime import date, datetime, timezone
from uuid import uuid4

from pgvector.sqlalchemy import Vector
from sqlalchemy import JSON, Date, DateTime, Float, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from backend.app.db import Base


def uid() -> str:
    return str(uuid4())


def now() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


class Identity:
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)


class Role(Base):
    __tablename__ = "roles"
    name: Mapped[str] = mapped_column(String(32), primary_key=True)


class Permission(Base):
    __tablename__ = "permissions"
    role: Mapped[str] = mapped_column(ForeignKey("roles.name"), primary_key=True)
    action: Mapped[str] = mapped_column(String(64), primary_key=True)


class Department(Identity, Base):
    __tablename__ = "departments"
    name: Mapped[str] = mapped_column(String(100), unique=True)


class OfficeLocation(Identity, Base):
    __tablename__ = "office_locations"
    name: Mapped[str] = mapped_column(String(100), unique=True)
    jurisdiction: Mapped[str] = mapped_column(String(32))


class Employee(Identity, Base):
    __tablename__ = "employees"
    name: Mapped[str] = mapped_column(String(100))
    department_id: Mapped[str] = mapped_column(ForeignKey("departments.id"))
    location_id: Mapped[str] = mapped_column(ForeignKey("office_locations.id"))
    jurisdiction: Mapped[str] = mapped_column(String(32))
    employment_type: Mapped[str] = mapped_column(String(32), default="full_time")
    hired_on: Mapped[date] = mapped_column(Date)


class User(Identity, Base):
    __tablename__ = "users"
    email: Mapped[str] = mapped_column(String(254), unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(Text)
    role: Mapped[str] = mapped_column(ForeignKey("roles.name"))
    employee_id: Mapped[str] = mapped_column(ForeignKey("employees.id"), unique=True)
    active: Mapped[bool] = mapped_column(default=True)


class AuthSession(Identity, Base):
    __tablename__ = "auth_sessions"
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id"), index=True)
    access_hash: Mapped[str] = mapped_column(String(64), unique=True)
    refresh_hash: Mapped[str] = mapped_column(String(64), unique=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime)
    refresh_expires_at: Mapped[datetime] = mapped_column(DateTime)
    revoked: Mapped[bool] = mapped_column(default=False)


class Policy(Identity, Base):
    __tablename__ = "policies"
    title: Mapped[str] = mapped_column(String(200))
    owner: Mapped[str] = mapped_column(String(100), default="People Operations")


class PolicyVersion(Identity, Base):
    __tablename__ = "policy_versions"
    __table_args__ = (UniqueConstraint("policy_id", "version"),)
    policy_id: Mapped[str] = mapped_column(ForeignKey("policies.id"), index=True)
    version: Mapped[int] = mapped_column(Integer)
    status: Mapped[str] = mapped_column(String(20), default="draft", index=True)
    effective_date: Mapped[date] = mapped_column(Date)
    expiration_date: Mapped[date | None] = mapped_column(Date)
    jurisdiction: Mapped[str] = mapped_column(String(32), default="CA-ON")
    employment_types: Mapped[list] = mapped_column(JSON, default=lambda: ["full_time"])
    roles: Mapped[list] = mapped_column(JSON, default=lambda: ["employee", "hr_admin", "system_admin"])
    department_ids: Mapped[list] = mapped_column(JSON, default=list)
    checksum: Mapped[str] = mapped_column(String(64), index=True)
    source_path: Mapped[str] = mapped_column(Text)
    indexed: Mapped[bool] = mapped_column(default=False)


class PolicyChunk(Identity, Base):
    __tablename__ = "policy_chunks"
    __table_args__ = (UniqueConstraint("version_id", "ordinal"),)
    version_id: Mapped[str] = mapped_column(ForeignKey("policy_versions.id"), index=True)
    ordinal: Mapped[int] = mapped_column(Integer)
    section: Mapped[str] = mapped_column(String(200))
    page: Mapped[int | None] = mapped_column(Integer)
    text: Mapped[str] = mapped_column(Text)


class PolicyEmbedding(Identity, Base):
    __tablename__ = "policy_embeddings"
    __table_args__ = (UniqueConstraint("chunk_id", "model"),)
    chunk_id: Mapped[str] = mapped_column(ForeignKey("policy_chunks.id"), index=True)
    model: Mapped[str] = mapped_column(String(100))
    vector: Mapped[list] = mapped_column(JSON().with_variant(Vector(256), "postgresql"))


class Conversation(Identity, Base):
    __tablename__ = "conversations"
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id"), index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=now)


class Message(Identity, Base):
    __tablename__ = "messages"
    conversation_id: Mapped[str] = mapped_column(ForeignKey("conversations.id", ondelete="CASCADE"))
    question: Mapped[str] = mapped_column(Text)
    response: Mapped[dict] = mapped_column(JSON)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=now)


class MessageCitation(Base):
    __tablename__ = "message_citations"
    message_id: Mapped[str] = mapped_column(ForeignKey("messages.id", ondelete="CASCADE"), primary_key=True)
    chunk_id: Mapped[str] = mapped_column(ForeignKey("policy_chunks.id"), primary_key=True)


class LeaveBalance(Base):
    __tablename__ = "employee_leave_balances"
    employee_id: Mapped[str] = mapped_column(ForeignKey("employees.id"), primary_key=True)
    vacation_days: Mapped[float] = mapped_column(Float)
    sick_days: Mapped[float] = mapped_column(Float)


class LeaveRecord(Identity, Base):
    __tablename__ = "leave_records"
    employee_id: Mapped[str] = mapped_column(ForeignKey("employees.id"), index=True)
    start_date: Mapped[date] = mapped_column(Date)
    days: Mapped[float] = mapped_column(Float)
    kind: Mapped[str] = mapped_column(String(20))


class IngestionJob(Identity, Base):
    __tablename__ = "ingestion_jobs"
    version_id: Mapped[str] = mapped_column(ForeignKey("policy_versions.id"))
    status: Mapped[str] = mapped_column(String(20))
    chunks: Mapped[int] = mapped_column(default=0)
    error: Mapped[str | None] = mapped_column(Text)
    duration_ms: Mapped[float] = mapped_column(default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=now)


class DataQualityResult(Identity, Base):
    __tablename__ = "data_quality_results"
    job_id: Mapped[str] = mapped_column(ForeignKey("ingestion_jobs.id"))
    passed: Mapped[bool] = mapped_column()
    findings: Mapped[list] = mapped_column(JSON)


class EvaluationDataset(Identity, Base):
    __tablename__ = "evaluation_datasets"
    version: Mapped[str] = mapped_column(String(80), unique=True)
    records: Mapped[list] = mapped_column(JSON)


class EvaluationRun(Identity, Base):
    __tablename__ = "evaluation_runs"
    created_at: Mapped[datetime] = mapped_column(DateTime, default=now)
    provenance: Mapped[dict] = mapped_column(JSON)
    metrics: Mapped[dict] = mapped_column(JSON)
    approved_baseline: Mapped[bool] = mapped_column(default=False)


class EvaluationResult(Identity, Base):
    __tablename__ = "evaluation_results"
    run_id: Mapped[str] = mapped_column(ForeignKey("evaluation_runs.id"), index=True)
    question_id: Mapped[str] = mapped_column(String(100))
    scores: Mapped[dict] = mapped_column(JSON)


class Feedback(Identity, Base):
    __tablename__ = "feedback"
    __table_args__ = (UniqueConstraint("message_id", "user_id"),)
    message_id: Mapped[str] = mapped_column(ForeignKey("messages.id", ondelete="CASCADE"))
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id"))
    helpful: Mapped[bool] = mapped_column()


class AuditLog(Identity, Base):
    __tablename__ = "audit_logs"
    user_id: Mapped[str | None] = mapped_column(ForeignKey("users.id"))
    action: Mapped[str] = mapped_column(String(80))
    resource: Mapped[str] = mapped_column(String(100))
    allowed: Mapped[bool] = mapped_column()
    request_id: Mapped[str] = mapped_column(String(36), default=uid)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=now)


class ModelVersion(Base):
    __tablename__ = "model_versions"
    id: Mapped[str] = mapped_column(String(100), primary_key=True)
    configuration: Mapped[dict] = mapped_column(JSON)


class PromptVersion(Base):
    __tablename__ = "prompt_versions"
    id: Mapped[str] = mapped_column(String(100), primary_key=True)
    text: Mapped[str] = mapped_column(Text)
