"""Standalone stdio MCP. Trusted launcher supplies a short-lived API session token."""
import os

from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from fastapi import HTTPException

from backend.app.db import SessionLocal
from backend.app.security import authenticate
from backend.app.tools import execute_tool

server = MCPServer("peopleops", version="0.1.0", instructions="Read-only fictional HR tools. Identity is bound to the launcher session.")


def invoke(name: str, arguments: dict) -> dict:
    token = os.environ.get("PEOPLEOPS_ACCESS_TOKEN", "")
    with SessionLocal() as db:
        try:
            user = authenticate(db, token)
            return execute_tool(db, user, name, arguments)
        except HTTPException as exc:
            raise ToolError(str(exc.detail)) from exc


@server.tool()
def search_hr_policies(query: str) -> dict:
    """Search policies authorized for the authenticated employee."""
    return invoke("search_hr_policies", {"query": query})


@server.tool()
def get_policy_details(policy_id: str) -> dict:
    """Read the currently applicable policy."""
    return invoke("get_policy_details", {"policy_id": policy_id})


@server.tool()
def get_policy_version(policy_id: str, version_id: str) -> dict:
    """Read a policy version; historical access requires an administrator."""
    return invoke("get_policy_version", {"policy_id": policy_id, "version_id": version_id})


@server.tool()
def get_leave_balance() -> dict:
    """Read only the authenticated employee's synthetic leave balance."""
    return invoke("get_leave_balance", {})


@server.tool()
def get_benefits_information() -> dict:
    """Read applicable fictional benefits policy information."""
    return invoke("get_benefits_information", {})


@server.tool()
def get_onboarding_checklist() -> dict:
    """Read the authorized onboarding checklist."""
    return invoke("get_onboarding_checklist", {})


@server.tool()
def get_hr_contact() -> dict:
    """Find the employee's regional HR service channel."""
    return invoke("get_hr_contact", {})


@server.tool()
def get_policy_updates() -> dict:
    """List recent authorized policy updates."""
    return invoke("get_policy_updates", {})


if __name__ == "__main__":
    server.run(transport="stdio")
