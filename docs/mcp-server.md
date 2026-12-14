# MCP server

The standalone server uses official MCP Python SDK 2.3 `MCPServer` with stdio.
Run `python -m backend.app.mcp_server` with the same `DATABASE_URL` and document
storage as the API. The trusted launcher supplies `PEOPLEOPS_ACCESS_TOKEN` from
an API login. It expires after 15 minutes by default and is checked on every call.
Do not put tokens into prompts, tool arguments, committed configuration or logs.

Tools: `search_hr_policies`, `get_policy_details`, `get_policy_version`,
`get_leave_balance`, `get_benefits_information`, `get_onboarding_checklist`,
`get_hr_contact`, `get_policy_updates`.

Employee identity is derived from the session. There is no employee-ID argument,
arbitrary SQL, or write tool. Calls reuse the API's policy filters and record audit
entries. Typed SDK signatures generate input schemas. Internal tool validation
rejects unknown arguments.

The integration script `python scripts/mcp_smoke.py` starts the server inside the
Compose backend container, initializes a real stdio client and checks tool listing,
an authorized balance and a denied policy. It passes the session via environment,
not command-line text. SDK direct-dispatch tests also cover invalid sessions.

HTTP MCP/OAuth discovery and multi-user remote hosting are not implemented. Each
stdio process is bound to one launcher's session. The chat orchestrator currently
calls the same tool service in-process rather than making MCP transport calls.
