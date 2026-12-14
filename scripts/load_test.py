"""Small repeatable local smoke load; never a production capacity claim."""
import concurrent.futures
import json
import platform
import statistics
import time
from pathlib import Path

import httpx
from dotenv import dotenv_values


def main():
    config = dotenv_values(".env")
    with httpx.Client(base_url="http://127.0.0.1:8000", timeout=60) as client:
        login = client.post("/api/v1/auth/login", json={"email": "employee@meridian.example", "password": config["DEMO_PASSWORD"]})
        login.raise_for_status()
        client.headers["Authorization"] = "Bearer " + login.json()["access_token"]
        def request(_):
            started = time.perf_counter()
            response = client.post("/api/v1/chat", json={"question": "What is the annual vacation policy?"})
            return (time.perf_counter() - started) * 1000, response.status_code
        started = time.perf_counter()
        with concurrent.futures.ThreadPoolExecutor(max_workers=4) as executor:
            results = list(executor.map(request, range(20)))
        elapsed = time.perf_counter() - started
        values = sorted(t for t, _ in results)
        payload = {"requests": 20, "concurrency": 4, "provider": "extractive", "platform": platform.platform(),
                   "mean_ms": statistics.mean(values), "p95_ms": values[18], "requests_per_second": 20 / elapsed,
                   "errors": sum(status != 200 for _, status in results),
                   "limitations": "Local smoke load only; 20 requests, no live model, no resource utilization sampling."}
        Path("runtime/load-results.json").write_text(json.dumps(payload, indent=2), encoding="utf-8")
        print(json.dumps(payload, indent=2))


if __name__ == "__main__":
    main()
