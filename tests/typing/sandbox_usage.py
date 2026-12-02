"""Consumer-side type smoke for class and instance access, suitable for mypy or Pyright."""

from typing_extensions import assert_type

from agent_sandbox_sdk import AgentSandbox, CurrentSandboxInfo, models
from agent_sandbox_sdk.client import AsyncSandbox, Sandbox


def manage(client: AgentSandbox, team_id: str, sandbox_id: str) -> None:
    sb = client.Sandbox.create(template_id="base", team_id=team_id)
    assert_type(sb, Sandbox)
    assert_type(client.Sandbox.get_info(sandbox_id, team_id=team_id), CurrentSandboxInfo)
    assert_type(sb.get_info(), CurrentSandboxInfo)
    assert_type(sb.connect(timeout=300), Sandbox)
    assert_type(sb.pause(memory=False), models.EmptyOperationResult)
    assert_type(sb.update(timeout=300), models.EmptyOperationResult)
    assert_type(sb.allocate_l4_endpoint(internal_port=8080), models.L4EndpointInfo)
    assert_type(sb.commands.run("true").stdout, str)
    assert_type(client.Sandbox.kill(sandbox_id, team_id=team_id), models.EmptyOperationResult)
    assert_type(sb.kill(), models.EmptyOperationResult)
    assert_type(client.Team.create(team_name="demo"), models.TeamCreateResult)


async def manage_async(client: AgentSandbox, team_id: str, sandbox_id: str) -> None:
    sb = await client.AsyncSandbox.create(template_id="base", team_id=team_id)
    assert_type(sb, AsyncSandbox)
    assert_type(await client.AsyncSandbox.connect(sandbox_id, team_id=team_id), AsyncSandbox)
    assert_type(await sb.connect(), AsyncSandbox)
    assert_type(await sb.get_info(), CurrentSandboxInfo)
    assert_type(await sb.update(timeout=300), models.EmptyOperationResult)
    assert_type(await sb.pause(memory=True), models.EmptyOperationResult)
    assert_type(await sb.allocate_l4_endpoint(internal_port=8080), models.L4EndpointInfo)
    assert_type(await client.AsyncSandbox.kill(sandbox_id, team_id=team_id), models.EmptyOperationResult)
    assert_type(await sb.kill(), models.EmptyOperationResult)
