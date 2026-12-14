"""Run against the local Compose API without printing credentials."""
import json
from pathlib import Path

import httpx
from dotenv import dotenv_values

config = dotenv_values(".env")
with httpx.Client(base_url="http://127.0.0.1:8000", timeout=120) as client:
    assert client.get("/health").status_code == 200
    response = client.post("/api/v1/auth/login", json={"email": "employee@meridian.example", "password": config["DEMO_PASSWORD"]})
    response.raise_for_status()
    client.headers["Authorization"] = "Bearer " + response.json()["access_token"]
    chat = client.post("/api/v1/chat", json={"question": "What is my annual vacation entitlement?"})
    chat.raise_for_status()
    result = chat.json()
    assert result["supported"] and "20 vacation" in result["answer"], result
    assert client.get(result["citations"][0]["url"]).status_code == 200
    assert client.get("/api/v1/admin/users").status_code == 403
    response = client.post("/api/v1/auth/login", json={"email": "hr_admin@meridian.example", "password": config["DEMO_PASSWORD"]})
    response.raise_for_status()
    client.headers["Authorization"] = "Bearer " + response.json()["access_token"]
    evaluation = client.post("/api/v1/evaluations/run")
    evaluation.raise_for_status()
    payload = evaluation.json()
    Path("runtime").mkdir(exist_ok=True)
    Path("runtime/benchmark-results.json").write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print(json.dumps({"smoke": "passed", "evaluation": payload["metrics"]}, indent=2))
