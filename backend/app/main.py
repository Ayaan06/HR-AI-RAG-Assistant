import hashlib
import json
import logging
import time
from collections import defaultdict, deque
from datetime import date
from pathlib import Path

from fastapi import Depends, FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, StreamingResponse
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select, text
from sqlalchemy.orm import Session

from backend.app.config import settings
from backend.app.db import get_db
from backend.app.models import (
    AuditLog,
    AuthSession,
    Conversation,
    DataQualityResult,
    EvaluationRun,
    Feedback,
    IngestionJob,
    Message,
    MessageCitation,
    Policy,
    PolicyVersion,
    User,
    now,
    uid,
)
from backend.app.rag import answer
from backend.app.security import (
    audit,
    authorized_versions,
    current_user,
    digest,
    issue_session,
    mask,
    passwords,
    require_admin,
)
from backend.app.tools import execute_tool
from pipelines.ingestion import ALLOWED_EXTENSIONS, ingest
from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor

app = FastAPI(title="PeopleOps AI", version="0.1.0")
FastAPIInstrumentor.instrument_app(app, excluded_urls="health")
app.add_middleware(CORSMiddleware, allow_origins=[settings.frontend_origin],
                  allow_methods=["GET", "POST", "DELETE"], allow_headers=["Authorization", "Content-Type"])
logger = logging.getLogger("peopleops")
limits: dict[str, deque] = defaultdict(deque)


@app.middleware("http")
async def request_metrics(request: Request, call_next):
    started = time.perf_counter()
    request_id = uid()
    # Single-process local limiter. Production must enforce distributed limits at ingress.
    if request.url.path.endswith(("/login", "/chat", "/refresh")):
        key = (request.client.host if request.client else "unknown") + request.url.path
        queue = limits[key]
        cutoff = time.monotonic() - 60
        while queue and queue[0] < cutoff:
            queue.popleft()
        if len(queue) >= 60:
            from fastapi.responses import JSONResponse
            return JSONResponse({"detail": "Rate limit exceeded"}, status_code=429)
        queue.append(time.monotonic())
    response = await call_next(request)
    response.headers["X-Request-ID"] = request_id
    response.headers["X-Content-Type-Options"] = "nosniff"
    logger.info(json.dumps({"request_id": request_id, "method": request.method,
                           "status": response.status_code, "duration_ms": (time.perf_counter() - started) * 1000}))
    return response


class Login(BaseModel):
    email: str = Field(max_length=254)
    password: str = Field(max_length=200)


class Refresh(BaseModel):
    refresh_token: str = Field(max_length=200)


class Chat(BaseModel):
    model_config = ConfigDict(extra="forbid")
    question: str = Field(min_length=3, max_length=2000)
    conversation_id: str | None = None


class FeedbackInput(BaseModel):
    message_id: str
    helpful: bool


@app.get("/health")
def health(db: Session = Depends(get_db)):
    db.execute(text("SELECT 1"))
    return {"status": "ok", "provider": settings.llm_provider}


@app.post("/api/v1/auth/login")
def login(body: Login, db: Session = Depends(get_db)):
    user = db.scalar(select(User).where(User.email == body.email.lower()))
    if not user or not user.active or not passwords.verify(body.password, user.password_hash):
        raise HTTPException(401, "Invalid credentials")
    return issue_session(db, user)


@app.post("/api/v1/auth/refresh")
def refresh(body: Refresh, db: Session = Depends(get_db)):
    session = db.scalar(select(AuthSession).where(AuthSession.refresh_hash == digest(body.refresh_token),
                        AuthSession.revoked.is_(False), AuthSession.refresh_expires_at > now()).with_for_update())
    user = db.get(User, session.user_id) if session else None
    if not session or not user or not user.active:
        raise HTTPException(401, "Refresh session invalid")
    session.revoked = True
    return issue_session(db, user)


@app.post("/api/v1/auth/logout")
def logout(request: Request, user: User = Depends(current_user), db: Session = Depends(get_db)):
    token = request.headers.get("authorization", "").removeprefix("Bearer ")
    session = db.scalar(select(AuthSession).where(AuthSession.access_hash == digest(token)))
    if session:
        session.revoked = True
        db.commit()
    return {"logged_out": True}


@app.get("/api/v1/auth/me")
def me(user: User = Depends(current_user)):
    return {"id": user.id, "email": user.email, "role": user.role}


def owned_conversation(db: Session, user: User, conversation_id: str) -> Conversation:
    conversation = db.get(Conversation, conversation_id)
    if not conversation or conversation.user_id != user.id:
        raise HTTPException(404, "Conversation not found")
    return conversation


@app.post("/api/v1/chat")
def chat(body: Chat, user: User = Depends(current_user), db: Session = Depends(get_db)):
    if body.conversation_id:
        conversation = owned_conversation(db, user, body.conversation_id)
    else:
        conversation = Conversation(user_id=user.id)
        db.add(conversation)
        db.flush()
    previous = list(db.scalars(select(Message).where(Message.conversation_id == conversation.id)
                              .order_by(Message.created_at.desc()).limit(4)))
    result = answer(db, user, mask(body.question), [m.question for m in reversed(previous)])
    message = Message(conversation_id=conversation.id, question=mask(body.question), response=result)
    db.add(message)
    db.flush()
    for chunk_id in {c["chunk_id"] for c in result["citations"]}:
        db.add(MessageCitation(message_id=message.id, chunk_id=chunk_id))
    db.commit()
    return {**result, "conversation_id": conversation.id, "message_id": message.id}


@app.post("/api/v1/chat/stream")
def stream(body: Chat, user: User = Depends(current_user), db: Session = Depends(get_db)):
    result = chat(body, user, db)
    return StreamingResponse(iter([f"event: answer\ndata: {json.dumps(result)}\n\n"]), media_type="text/event-stream")


@app.get("/api/v1/conversations")
def conversations(user: User = Depends(current_user), db: Session = Depends(get_db)):
    return list(db.scalars(select(Conversation).where(Conversation.user_id == user.id)
                           .order_by(Conversation.created_at.desc()).limit(100)))


@app.get("/api/v1/conversations/{conversation_id}")
def conversation_detail(conversation_id: str, user: User = Depends(current_user), db: Session = Depends(get_db)):
    owned_conversation(db, user, conversation_id)
    messages = list(db.scalars(select(Message).where(Message.conversation_id == conversation_id)
                               .order_by(Message.created_at)))
    allowed = {v.id for v in authorized_versions(db, user)}
    # Stored answers can contain excerpts. Withdraw the entire answer after scope/version changes.
    return [{"id": m.id, "question": m.question,
             "response": m.response if all(c["version_id"] in allowed for c in m.response.get("citations", []))
             else {"answer": "This policy response is no longer available. Please ask again.", "citations": []}}
            for m in messages]


@app.delete("/api/v1/conversations/{conversation_id}")
def delete_conversation(conversation_id: str, user: User = Depends(current_user), db: Session = Depends(get_db)):
    db.delete(owned_conversation(db, user, conversation_id))
    db.commit()
    return {"deleted": True}


@app.post("/api/v1/feedback")
def feedback(body: FeedbackInput, user: User = Depends(current_user), db: Session = Depends(get_db)):
    message = db.get(Message, body.message_id)
    if not message:
        raise HTTPException(404, "Message not found")
    owned_conversation(db, user, message.conversation_id)
    record = db.scalar(select(Feedback).where(Feedback.message_id == message.id, Feedback.user_id == user.id))
    if record:
        record.helpful = body.helpful
    else:
        db.add(Feedback(message_id=message.id, user_id=user.id, helpful=body.helpful))
    db.commit()
    return {"saved": True}


def policy_rows(db: Session, versions):
    return [{"id": v.policy_id, "version_id": v.id, "title": policy.title,
             "version": v.version, "status": v.status, "indexed": v.indexed,
             "effective_date": str(v.effective_date), "jurisdiction": v.jurisdiction} for v in versions
            if (policy := db.get(Policy, v.policy_id)) is not None]


@app.get("/api/v1/policies")
def policies(user: User = Depends(current_user), db: Session = Depends(get_db)):
    return policy_rows(db, authorized_versions(db, user))


@app.get("/api/v1/admin/policies")
def admin_policies(user: User = Depends(current_user), db: Session = Depends(get_db)):
    require_admin(user, db)
    return policy_rows(db, db.scalars(select(PolicyVersion)))


@app.post("/api/v1/policies/upload")
async def upload(file: UploadFile = File(...), title: str = Form(...), policy_id: str | None = Form(None),
                 jurisdiction: str = Form("ALL"), effective_date: date = Form(...),
                 user: User = Depends(current_user), db: Session = Depends(get_db)):
    require_admin(user, db)
    extension = Path(file.filename or "").suffix.lower()
    if extension not in ALLOWED_EXTENSIONS:
        raise HTTPException(422, "Unsupported document format")
    content = await file.read(settings.max_upload_bytes + 1)
    if len(content) > settings.max_upload_bytes:
        raise HTTPException(413, "Document exceeds size limit")
    checksum = hashlib.sha256(content).hexdigest()
    if db.scalar(select(PolicyVersion).where(PolicyVersion.checksum == checksum)):
        raise HTTPException(409, "Document already uploaded")
    if not title.strip() or len(title) > 200 or jurisdiction not in {"ALL", "CA-ON", "CA-BC", "CA-QC", "UK", "US-NY"}:
        raise HTTPException(422, "Invalid policy metadata")
    policy = db.get(Policy, policy_id) if policy_id else Policy(title=title)
    if not policy:
        raise HTTPException(404, "Policy not found")
    db.add(policy)
    db.flush()
    versions = list(db.scalars(select(PolicyVersion).where(PolicyVersion.policy_id == policy.id)))
    path = Path(settings.storage_path) / "bronze" / (uid() + extension)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(content)
    version = PolicyVersion(policy_id=policy.id, version=max((v.version for v in versions), default=0) + 1,
                            effective_date=effective_date, jurisdiction=jurisdiction,
                            source_path=str(path), checksum=checksum)
    db.add(version)
    db.commit()
    audit(db, user, "upload", version.id)
    return {"policy_id": policy.id, "version_id": version.id, "status": "draft"}


@app.get("/api/v1/policies/{policy_id}")
def policy_detail(policy_id: str, user: User = Depends(current_user), db: Session = Depends(get_db)):
    return execute_tool(db, user, "get_policy_details", {"policy_id": policy_id})


@app.get("/api/v1/policies/{policy_id}/versions")
def policy_versions(policy_id: str, user: User = Depends(current_user), db: Session = Depends(get_db)):
    return policy_rows(db, [v for v in authorized_versions(db, user, historical=True) if v.policy_id == policy_id])


@app.get("/api/v1/policies/{policy_id}/document")
def document(policy_id: str, version_id: str | None = None,
             user: User = Depends(current_user), db: Session = Depends(get_db)):
    version = next((v for v in authorized_versions(db, user, historical=True)
                    if v.policy_id == policy_id and (not version_id or v.id == version_id)), None)
    if not version:
        raise HTTPException(404, "Document unavailable")
    audit(db, user, "document_read", version.id)
    return FileResponse(version.source_path, filename=policy_id + Path(version.source_path).suffix,
                        content_disposition_type="attachment")


@app.post("/api/v1/policies/{policy_id}/approve")
def approve(policy_id: str, version_id: str, user: User = Depends(current_user), db: Session = Depends(get_db)):
    require_admin(user, db)
    version = db.get(PolicyVersion, version_id)
    if not version or version.policy_id != policy_id or version.status != "draft":
        raise HTTPException(409, "Draft version not found")
    version.status = "approved"
    db.commit()
    audit(db, user, "approve", version.id)
    return {"status": version.status, "indexed": version.indexed}


@app.post("/api/v1/policies/{policy_id}/archive")
def archive(policy_id: str, version_id: str, user: User = Depends(current_user), db: Session = Depends(get_db)):
    require_admin(user, db)
    version = db.get(PolicyVersion, version_id)
    if not version or version.policy_id != policy_id:
        raise HTTPException(404, "Version not found")
    version.status = "archived"
    db.commit()
    audit(db, user, "archive", version.id)
    return {"status": "archived"}


@app.post("/api/v1/pipelines/ingest")
def start_ingestion(version_id: str, user: User = Depends(current_user), db: Session = Depends(get_db)):
    require_admin(user, db)
    version = db.get(PolicyVersion, version_id)
    if not version:
        raise HTTPException(404, "Version not found")
    try:
        return ingest(db, version)
    except ValueError as exc:
        raise HTTPException(409, str(exc)) from exc


@app.get("/api/v1/pipelines/jobs")
def jobs(user: User = Depends(current_user), db: Session = Depends(get_db)):
    require_admin(user, db)
    return list(db.scalars(select(IngestionJob).order_by(IngestionJob.created_at.desc()).limit(100)))


@app.get("/api/v1/pipelines/quality")
def quality(user: User = Depends(current_user), db: Session = Depends(get_db)):
    require_admin(user, db)
    return list(db.scalars(select(DataQualityResult).limit(100)))


@app.post("/api/v1/evaluations/run")
def evaluate(user: User = Depends(current_user), db: Session = Depends(get_db)):
    require_admin(user, db)
    from evaluations.runner import run_evaluation
    return run_evaluation(db)


@app.get("/api/v1/evaluations/results")
def evaluation_results(user: User = Depends(current_user), db: Session = Depends(get_db)):
    require_admin(user, db)
    return list(db.scalars(select(EvaluationRun).order_by(EvaluationRun.created_at.desc()).limit(30)))


@app.get("/api/v1/admin/audit")
def audit_logs(user: User = Depends(current_user), db: Session = Depends(get_db)):
    require_admin(user, db, system=True)
    return list(db.scalars(select(AuditLog).order_by(AuditLog.created_at.desc()).limit(100)))


@app.get("/api/v1/admin/users")
def users(user: User = Depends(current_user), db: Session = Depends(get_db)):
    require_admin(user, db, system=True)
    return [{"id": u.id, "email": u.email, "role": u.role, "active": u.active} for u in db.scalars(select(User))]


@app.post("/api/v1/tools/{name}")
def tool(name: str, arguments: dict, user: User = Depends(current_user), db: Session = Depends(get_db)):
    from pydantic import ValidationError
    try:
        return execute_tool(db, user, name, arguments)
    except ValidationError as exc:
        raise HTTPException(422, "Invalid tool arguments") from exc


@app.get("/api/v1/pipelines/jobs/{job_id}")
def job_detail(job_id: str, user: User = Depends(current_user), db: Session = Depends(get_db)):
    require_admin(user, db)
    job = db.get(IngestionJob, job_id)
    if job is None:
        raise HTTPException(404, "Job not found")
    return job


@app.get("/api/v1/evaluations/results/{run_id}")
def evaluation_detail(run_id: str, user: User = Depends(current_user), db: Session = Depends(get_db)):
    require_admin(user, db)
    run = db.get(EvaluationRun, run_id)
    if run is None:
        raise HTTPException(404, "Evaluation run not found")
    return run


@app.post("/api/v1/evaluations/results/{run_id}/baseline")
def approve_baseline(run_id: str, user: User = Depends(current_user), db: Session = Depends(get_db)):
    require_admin(user, db, system=True)
    run = db.get(EvaluationRun, run_id)
    if run is None:
        raise HTTPException(404, "Evaluation run not found")
    if run.metrics.get("sample_count", 0) < 100:
        raise HTTPException(409, "Baseline requires at least 100 samples")
    for old in db.scalars(select(EvaluationRun).where(EvaluationRun.approved_baseline.is_(True))):
        old.approved_baseline = False
    run.approved_baseline = True
    db.commit()
    audit(db, user, "approve_baseline", run.id)
    return {"baseline_id": run.id}


@app.get("/api/v1/evaluations/trends")
def evaluation_trends(user: User = Depends(current_user), db: Session = Depends(get_db)):
    return evaluation_results(user, db)


@app.get("/api/v1/evaluations/reports")
def intelligence_report(user: User = Depends(current_user), db: Session = Depends(get_db)):
    require_admin(user, db)
    from pipelines.worker import report
    return report(db)


class UserUpdate(BaseModel):
    role: str = Field(pattern="^(employee|hr_admin|system_admin)$")
    active: bool


@app.post("/api/v1/admin/users/{user_id}")
def update_user(user_id: str, body: UserUpdate, user: User = Depends(current_user), db: Session = Depends(get_db)):
    require_admin(user, db, system=True)
    if user_id == user.id:
        raise HTTPException(409, "Cannot change your own administrator access")
    target = db.get(User, user_id)
    if target is None:
        raise HTTPException(404, "User not found")
    target.role, target.active = body.role, body.active
    for session in db.scalars(select(AuthSession).where(AuthSession.user_id == target.id)):
        session.revoked = True
    db.commit()
    audit(db, user, "update_user", target.id)
    return {"id": target.id, "role": target.role, "active": target.active}
