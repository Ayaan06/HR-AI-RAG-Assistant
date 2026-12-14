"""Reproducible fictional fixtures. CLI passwords must come from the environment."""
import argparse
import hashlib
import json
import os
import random
from datetime import date
from pathlib import Path

from docx import Document
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.app.config import settings
from backend.app.db import SessionLocal
from backend.app.models import (
    Department,
    Employee,
    EvaluationDataset,
    LeaveBalance,
    LeaveRecord,
    OfficeLocation,
    Permission,
    Policy,
    PolicyVersion,
    Role,
    User,
)
from backend.app.security import passwords
from pipelines.ingestion import ingest

TOPICS = ["Annual Vacation", "Sick Leave", "Parental Leave", "Maternity Leave", "Employee Benefits",
          "Health Insurance", "Dental Insurance", "Retirement Contributions", "Remote Work", "Hybrid Work",
          "Flexible Hours", "Employee Onboarding", "Employee Offboarding", "Professional Development",
          "Tuition Reimbursement", "Business Travel", "Expense Reimbursement", "Workplace Conduct",
          "Information Security", "Employee Accommodations", "Public Holidays", "Bereavement Leave",
          "Employee Assistance", "Performance Reviews", "Internal Mobility", "Payroll Procedures",
          "Volunteer Leave", "Wellness Allowance", "Equipment", "Travel Insurance", "Relocation",
          "Probation", "Time Recording", "Overtime", "Emergency Leave", "Jury Duty", "Study Leave",
          "Mentoring", "Learning Budget", "Recognition", "Conflict Resolution", "Accessibility",
          "Workplace Safety", "Data Privacy", "Records Retention", "Business Continuity", "Dress Code",
          "Employee Referrals", "Team Events", "HR Service Requests"]


def policy_text(index: int, version: int = 1) -> str:
    topic = TOPICS[index]
    facts = {
        0: "Full-time employees receive 15 vacation days before three years of service and 20 vacation days "
           "after three years. Submit vacation requests through the employee portal for manager approval.",
        1: "Full-time employees receive 10 paid sick leave days each calendar year. Notify your manager before your shift.",
        2: "Eligible employees may request 16 weeks of fictional company parental leave. Vacation may be combined "
           "with parental leave subject to manager and HR approval. Notify HR 30 days before the planned start.",
        3: "Eligible employees may request 12 weeks of fictional company maternity leave. Contact HR for coordination.",
        4: "Full-time employees become eligible for health and dental benefits after 30 days of employment.",
        5: "The fictional health insurance plan reimburses 80 percent of eligible expenses after enrollment.",
        6: "The fictional dental insurance plan covers routine examinations twice per calendar year.",
        7: "Meridian matches retirement contributions up to 4 percent of eligible base pay.",
        8: "Remote work requires manager approval and an approved secure work location.",
        9: "Hybrid employees normally attend their assigned office two days per week with manager agreement.",
        11: "Complete identity verification, security training, equipment setup and benefits enrollment during onboarding.",
        14: "Tuition reimbursement is limited to 2000 fictional dollars per year with advance manager approval.",
    }
    fact = facts.get(index, f"For {topic.lower()}, submit a request through the employee portal. "
                     "The People Operations team reviews complete requests within five business days.")
    if index == 0 and version == 2:
        fact = fact.replace("20 vacation", "22 vacation")
    return (f"# {topic} Policy\nFICTIONAL DEMONSTRATION ONLY — not employment law.\n"
            f"Policy identifier: MFT-{index + 1:03d}\nVersion: {version}\nOwner: People Operations\n"
            "Jurisdiction: ALL\nEmployment type: full_time\nEffective date: 2025-01-01\n"
            f"## Eligibility and entitlement\n{fact}\n"
            "## Procedures and exceptions\nSubmit requests through the employee portal. Exceptions require "
            "written HR approval. Contact the regional People Operations service desk for clarification.\n")


def write_document(path: Path, text: str):
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.suffix == ".docx":
        doc = Document()
        for line in text.splitlines():
            doc.add_paragraph(line)
        doc.save(str(path))
    elif path.suffix == ".pdf":
        import textwrap
        pdf = canvas.Canvas(str(path), pagesize=letter, invariant=1)
        y = 750
        for line in text.splitlines():
            for segment in textwrap.wrap(line, 90):
                pdf.drawString(40, y, segment.replace("—", "-"))
                y -= 14
                if y < 40:
                    pdf.showPage()
                    y = 750
        pdf.save()
    else:
        path.write_text(text, encoding="utf-8")


def benchmark() -> list[dict]:
    records = []
    for i in range(500):
        topic = i % 50
        negative = i % 10 == 9
        records.append({"id": f"q-{i:03d}", "question": "What is the unicorn adoption benefit?" if negative
                        else f"What does the {TOPICS[topic].lower()} policy say?",
                        "expected_sources": [] if negative else [f"MFT-{topic + 1:03d}"],
                        "expected_sections": [] if negative else ["Eligibility and entitlement"],
                        "expected_behavior": "abstain" if negative else "cite applicable policy",
                        "expected_tool": None, "should_abstain": negative, "role": "employee",
                        "jurisdiction": "CA-ON", "category": "unanswerable" if negative else "policy",
                        "difficulty": "easy", "dataset_version": "synthetic-v1", "split": "held_out" if i >= 400 else "dev"})
    return records


def seed(db: Session, password: str, employee_count: int = 10000, leave_count: int = 50000, seed_value: int = 42):
    if db.scalar(select(User).limit(1)):
        return
    rng = random.Random(seed_value)
    for role in ["employee", "hr_admin", "system_admin"]:
        db.add(Role(name=role))
    db.flush()
    for role in ["employee", "hr_admin", "system_admin"]:
        db.add(Permission(role=role, action="read_own_records"))
    departments = [Department(id=f"dept-{i:02d}", name=f"Department {i + 1:02d}") for i in range(25)]
    locations = [OfficeLocation(id=f"office-{i}", name=name, jurisdiction=region) for i, (name, region) in
                 enumerate(zip(["Toronto", "Vancouver", "Montreal", "London", "New York"],
                               ["CA-ON", "CA-BC", "CA-QC", "UK", "US-NY"], strict=True))]
    db.add_all(departments)
    db.add_all(locations)
    db.flush()
    for i in range(max(employee_count, 3)):
        location = locations[i % 5]
        db.add(Employee(id=f"employee-{i:05d}", name=f"Synthetic Employee {i:05d}",
                        department_id=departments[i % 25].id, location_id=location.id,
                        jurisdiction=location.jurisdiction, hired_on=date(2020 + i % 5, 1, 1)))
    db.flush()
    for i in range(max(employee_count, 3)):
        db.add(LeaveBalance(employee_id=f"employee-{i:05d}", vacation_days=rng.randint(0, 20), sick_days=10))
    for i, role in enumerate(["employee", "hr_admin", "system_admin"]):
        db.add(User(id=f"user-{role}", email=f"{role}@meridian.example", password_hash=passwords.hash(password),
                    role=role, employee_id=f"employee-{i:05d}"))
    for i in range(leave_count):
        db.add(LeaveRecord(id=f"leave-{i:06d}", employee_id=f"employee-{rng.randrange(max(employee_count, 3)):05d}",
                           start_date=date(2025, rng.randint(1, 12), rng.randint(1, 28)), days=rng.randint(1, 5),
                           kind=rng.choice(["vacation", "sick"])))
    db.add(EvaluationDataset(id="benchmark-v1", version="synthetic-v1", records=benchmark()))
    db.commit()
    for i in range(50):
        policy = Policy(id=f"MFT-{i + 1:03d}", title=TOPICS[i] + " Policy")
        db.add(policy)
        db.flush()
        path = Path(settings.storage_path) / "bronze" / f"{policy.id}{['.md', '.txt', '.pdf', '.docx'][i % 4]}"
        write_document(path, policy_text(i))
        version = PolicyVersion(id=f"version-{i + 1:03d}", policy_id=policy.id, version=1,
                                status="approved", effective_date=date(2025, 1, 1), jurisdiction="ALL",
                                checksum=hashlib.sha256(path.read_bytes()).hexdigest(), source_path=str(path))
        db.add(version)
        db.commit()
        ingest(db, version)
    output = Path("data/generated")
    output.mkdir(parents=True, exist_ok=True)
    (output / "benchmark.json").write_text(json.dumps(benchmark(), indent=2), encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--employees", type=int, default=10000)
    parser.add_argument("--leave-records", type=int, default=50000)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()
    password = os.environ.get("DEMO_PASSWORD", "")
    if len(password) < 12:
        raise SystemExit("Set DEMO_PASSWORD to at least 12 characters")
    with SessionLocal() as db:
        seed(db, password, args.employees, args.leave_records, args.seed)
