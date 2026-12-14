import asyncio
import os

import httpx
from dotenv import dotenv_values
from mcp import ClientSession
from mcp.client.stdio import StdioServerParameters, stdio_client


async def main():
    config = dotenv_values(".env")
    with httpx.Client(base_url="http://127.0.0.1:8000") as client:
        response = client.post("/api/v1/auth/login", json={"email": "employee@meridian.example", "password": config["DEMO_PASSWORD"]})
        response.raise_for_status()
        token = response.json()["access_token"]
    params = StdioServerParameters(command="docker", args=["compose", "exec", "-T", "-e", "PEOPLEOPS_ACCESS_TOKEN",
        "backend", "python", "-m", "backend.app.mcp_server"], env={**os.environ, "PEOPLEOPS_ACCESS_TOKEN": token})
    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write, read_timeout_seconds=30) as session:
            await session.initialize()
            result = await session.list_tools()
            assert len(result.tools) == 8
            balance = await session.call_tool("get_leave_balance", {})
            assert not balance.is_error
            denied = await session.call_tool("get_policy_details", {"policy_id": "nonexistent"})
            assert denied.is_error
            print("MCP stdio: initialization, 8 tools, own balance and denied policy verified")


if __name__ == "__main__":
    asyncio.run(main())
