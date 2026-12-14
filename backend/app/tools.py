from fastapi import HTTPException
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.app.models import Employee, LeaveBalance, Policy, PolicyChunk, User
from backend.app.security import audit, authorized_versions


class ToolArguments(BaseModel):
    model_config = ConfigDict(extra="forbid")
    query: str = Field(default="", max_length=2000)
    policy_id: str | None = Field(default=None, max_length=100)
    version_id: str | None = Field(default=None, max_length=100)


TOOLS = {"search_hr_policies", "get_policy_details", "get_policy_version", "get_leave_balance",
         "get_benefits_information", "get_onboarding_checklist", "get_hr_contact", "get_policy_updates"}


def execute_tool(db: Session, user: User, name: str, arguments: dict) -> dict:
    if name not in TOOLS:
        raise HTTPException(400, "Tool is not allowed")
    args = ToolArguments.model_validate(arguments)
    audit(db, user, "tool:" + name, "self")
    if name == "get_leave_balance":
        balance = db.get(LeaveBalance, user.employee_id)
        if not balance:
            raise HTTPException(404, "Balance not available")
        return {"vacation_days": balance.vacation_days, "sick_days": balance.sick_days, "synthetic": True}
    if name == "get_hr_contact":
        employee = db.get(Employee, user.employee_id)
        if employee is None:
            raise HTTPException(404, "Employee not found")
        return {"jurisdiction": employee.jurisdiction, "channel": "Employee portal / People Operations", "synthetic": True}
    if name in {"search_hr_policies", "get_benefits_information", "get_onboarding_checklist"}:
        from backend.app.rag import retrieve
        query = args.query or ("employee benefits" if name == "get_benefits_information" else "employee onboarding")
        return {"results": retrieve(db, user, query)}
    versions = authorized_versions(db, user, historical=name == "get_policy_version")
    if name == "get_policy_updates":
        return {"updates": [{"policy_id": v.policy_id, "version": v.version, "effective_date": str(v.effective_date)}
                            for v in sorted(versions, key=lambda v: v.effective_date, reverse=True)[:20]]}
    version = next((v for v in versions if v.policy_id == args.policy_id
                    and (name != "get_policy_version" or v.id == args.version_id)), None)
    if not version:
        raise HTTPException(404, "Policy not available")
    policy = db.get(Policy, version.policy_id)
    if policy is None:
        raise HTTPException(404, "Policy not found")
    return {"policy_id": version.policy_id, "title": policy.title,
            "version": version.version, "content": [c.text for c in db.scalars(select(PolicyChunk)
                                                      .where(PolicyChunk.version_id == version.id))]}
