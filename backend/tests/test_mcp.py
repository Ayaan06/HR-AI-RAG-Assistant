import asyncio
import pytest
from mcp.server.mcpserver.exceptions import ToolError

from backend.app import mcp_server
from backend.app.models import User
from backend.app.security import issue_session
from backend.tests.test_api import setup  # noqa: F401


def test_sdk_tools_require_identity(setup, monkeypatch):  # noqa: F811
    _client, db, _headers = setup
    class BoundSession:
        def __enter__(self):
            return db
        def __exit__(self, *args):
            pass
    monkeypatch.setattr(mcp_server, "SessionLocal", BoundSession)
    monkeypatch.setenv("PEOPLEOPS_ACCESS_TOKEN", issue_session(db, db.get(User, "user-employee"))["access_token"])
    async def exercise():
        tools = await mcp_server.server.list_tools()
        assert len(tools) == 8
        result = await mcp_server.server.call_tool("get_leave_balance", {})
        assert not result.is_error
        monkeypatch.setenv("PEOPLEOPS_ACCESS_TOKEN", "invalid")
        with pytest.raises(ToolError, match="Session invalid"):
            await mcp_server.server.call_tool("get_leave_balance", {})
    asyncio.run(exercise())
