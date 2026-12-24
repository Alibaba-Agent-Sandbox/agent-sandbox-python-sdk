"""Consumer-side type smoke for class and instance access, suitable for mypy or Pyright."""

from typing_extensions import assert_type

from agent_sandbox_sdk import AgentSandbox, models
from agent_sandbox_sdk.client import AsyncSandbox, Sandbox


def manage(client: AgentSandbox, team_id: str, sandbox_id: str) -> None:
    sb = client.Sandbox.create(template_id="base", team_id=team_id)
    assert_type(sb, Sandbox)
    assert_type(client.Sandbox.get_info(sandbox_id, team_id=team_id), models.SandboxInfo)
    assert_type(sb.get_info(), models.SandboxInfo)
    assert_type(sb.connect(timeout=300), Sandbox)
    assert_type(sb.pause(memory=False), models.OperationSuccessResult)
    assert_type(sb.update(idle_timeout=None), models.SandboxInfo)
    assert_type(sb.allocate_l4_endpoint(internal_port=8080), models.L4EndpointInfo)
    sb.commands  # type: ignore[attr-defined]
    assert_type(client.Sandbox.kill(sandbox_id, team_id=team_id), models.OperationSuccessResult)
    assert_type(sb.kill(), models.OperationSuccessResult)
    assert_type(client.Team.create(name="demo"), models.TeamCreateResult)


async def manage_async(client: AgentSandbox, team_id: str, sandbox_id: str) -> None:
    sb = await client.AsyncSandbox.create(template_id="base", team_id=team_id)
    assert_type(sb, AsyncSandbox)
    assert_type(await client.AsyncSandbox.connect(sandbox_id, team_id=team_id), AsyncSandbox)
    assert_type(await sb.connect(), AsyncSandbox)
    sb.files  # type: ignore[attr-defined]
    assert_type(await sb.get_info(), models.SandboxInfo)
    assert_type(await sb.update(timeout=300), models.SandboxInfo)
    assert_type(await sb.pause(memory=True), models.OperationSuccessResult)
    assert_type(await sb.allocate_l4_endpoint(internal_port=8080), models.L4EndpointInfo)
    assert_type(await client.AsyncSandbox.kill(sandbox_id, team_id=team_id), models.OperationSuccessResult)
    assert_type(await sb.kill(), models.OperationSuccessResult)
