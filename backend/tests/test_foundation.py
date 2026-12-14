from datetime import date

import pytest
from fastapi import HTTPException
from sqlalchemy import create_engine, inspect
from sqlalchemy.orm import Session

from backend.app.db import Base
from backend.app.models import Department, Employee, OfficeLocation, Role, User
from backend.app.providers import local_vector
from backend.app.security import authenticate, issue_session, passwords
from pipelines.ingestion import chunk_text


def test_schema_and_revocable_session():
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)
    assert len(inspect(engine).get_table_names()) >= 24
    with Session(engine) as db:
        db.add(Role(name="employee"))
        db.add(Department(id="d", name="Engineering"))
        db.add(OfficeLocation(id="o", name="Toronto", jurisdiction="CA-ON"))
        db.flush()
        db.add(Employee(id="e", name="Synthetic", department_id="d", location_id="o",
                        jurisdiction="CA-ON", hired_on=date(2020, 1, 1)))
        db.flush()
        user = User(email="test@meridian.example", role="employee", employee_id="e",
                    password_hash=passwords.hash("fictional-test-password"))
        db.add(user)
        db.commit()
        tokens = issue_session(db, user)
        assert authenticate(db, tokens["access_token"]).id == user.id
        with pytest.raises(HTTPException):
            authenticate(db, "invalid")


def test_chunking_and_embeddings():
    chunks = list(chunk_text([(3, "# Vacation\n" + " ".join(f"word{i}" for i in range(100)))], 30, 5))
    assert len(chunks) == 4
    assert all(page == 3 and section == "Vacation" for page, section, _ in chunks)
    assert local_vector("vacation leave") == local_vector("vacation leave")
    assert len(local_vector("vacation")) == 256
    with pytest.raises(ValueError):
        list(chunk_text([], 10, 10))
