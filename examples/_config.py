"""Configuration shared by examples for the current-service preview."""

import os

from agent_sandbox_sdk import AgentSandbox


def client_for_team(team_id: str, endpoint: str | None = None) -> AgentSandbox:
    api_key = os.environ.get("SANDBOX_API_KEY") or None
    return AgentSandbox(
        endpoint=(endpoint or os.getenv("SANDBOX_POP_ENDPOINT") or os.getenv("SANDBOX_ENDPOINT")
                  or "sandbox.cn-hangzhou.aliyuncs.com"),
        sandbox_endpoint=os.getenv("E2B_API_URL") or None,
        api_key=api_key,
        api_key_team_id=team_id if api_key else None,
        request_timeout=20,
    )
