"""Static contract for Python plugin inference. Checked without sending any requests."""
from typing_extensions import assert_type

from agent_sandbox_sdk import AgentSandbox, AsyncSandboxHandle, DataConnection, DataPlanePlugin, SandboxHandle
from agent_sandbox_sdk.client import AsyncControlSandbox, ControlSandbox, Sandbox


class Translator(SandboxHandle[str]):
    @property
    def translation(self) -> str:
        return self.data


class AsyncTranslator(AsyncSandboxHandle[str]):
    @property
    def translation(self) -> str:
        return self.data


def language(connection: DataConnection) -> str:
    return connection.sandbox_id


async def check() -> None:
    plugin = DataPlanePlugin(sync=Translator, asynchronous=AsyncTranslator, bind=language, bind_async=language)
    client = AgentSandbox(endpoint="sandbox.example")
    assert_type(client.Sandbox.create(team_id="team"), Sandbox)
    sb = client.Sandbox.create(team_id="team", data_plane=plugin)
    assert_type(sb, Translator)
    assert_type(sb.translation, str)
    assert_type(sb.connect(), Translator)
    assert_type(sb.with_options(), Translator)
    assert_type(client.Sandbox.connect("id", team_id="team", data_plane=plugin), Translator)
    assert_type(client.Sandbox.connect("id", team_id="team", data_plane=None), ControlSandbox)
    assert_type(await client.AsyncSandbox.create(team_id="team", data_plane=None), AsyncControlSandbox)
    configured = AgentSandbox(endpoint="sandbox.example", data_plane=plugin)
    assert_type(configured.Sandbox.create(team_id="team"), Translator)
    assert_type(configured.with_options().Sandbox.connect("id", team_id="team"), Translator)
    other = await configured.AsyncSandbox.create(team_id="team")
    assert_type(other, AsyncTranslator)
    assert_type(await other.connect(), AsyncTranslator)
    assert_type(await client.AsyncSandbox.connect("id", team_id="team", data_plane=plugin), AsyncTranslator)
    # These errors must not disappear when installing a file plugin alongside the translator.
    sb.files  # type: ignore[attr-defined]
    other.commands  # type: ignore[attr-defined]
