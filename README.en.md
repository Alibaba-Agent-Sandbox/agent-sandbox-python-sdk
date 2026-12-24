# Agent Sandbox Python SDK

[简体中文](README.md)

Manage Alibaba Cloud Agent Sandbox templates, instances, snapshots and volumes in Python. The SDK provides control operations by default. Install and select the E2B plugin for commands, files and terminals, or [provide a plugin for your application](docs/client-options.md#为沙箱选择数据面插件).

The `0.0.1` candidate targets the Alibaba Cloud Sandbox `2026-12-15` control API. If your region returns `InvalidVersion`, use the preview on `main`. [Preview SDK](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/tree/main)

Upgrading from preview? Check the [migration guide](docs/versions.md). Use RAM credentials to create or reconnect to a sandbox. Commands and files use the instance token from the connection response.

## Install the candidate from source

Use Python 3.10 or later. Run these commands from the candidate directory shown below. The last command prints `0.0.1`. [Candidate source](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/tree/0.0.1)

```bash
git clone --branch 0.0.1 --single-branch https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk.git
cd agent-sandbox-python-sdk
python3 -m venv .venv
source .venv/bin/activate
python -m pip install .
python -c "import agent_sandbox_sdk; print(agent_sandbox_sdk.__version__)"
```

## Create a sandbox from a template and run a command

This example requires the E2B plugin. For control operations such as `sb.get_info()`, `sb.pause()` or `sb.kill()`, use `AgentSandbox(endpoint=endpoint)` with the SDK alone.

```bash
python -m pip install "git+https://github.com/Alibaba-Agent-Sandbox/data-plane-plugin.git@main#subdirectory=e2b/python/1.0.0"
```

Use a ready second-generation Linux template running envd with Python 3 and a RAM identity allowed to create and delete sandboxes in its team. Set `SANDBOX_POP_ENDPOINT`, `SANDBOX_TEAM_ID`, and `SANDBOX_TEMPLATE_ID` to the regional service endpoint, team ID, and template ID. If your app already has an AccessKey pair, [create a credential and pass `credential=cred` (Chinese)](docs/configuration.md#配置-ram-凭据) without setting credential environment variables.

```python
import os

from agent_sandbox_e2b import E2BPlugin
from agent_sandbox_sdk import AgentSandbox

client = AgentSandbox(endpoint=os.environ["SANDBOX_POP_ENDPOINT"], data_plane=E2BPlugin())
sb = client.Sandbox.create(
    team_id=os.environ["SANDBOX_TEAM_ID"],
    template_id=os.environ["SANDBOX_TEMPLATE_ID"],
    timeout=120,
)
try:
    sb.files.write("/tmp/hello.py", 'print("Hello from the sandbox!")\n')
    result = sb.commands.run("python3 /tmp/hello.py")
    print(result.stdout, end="")
finally:
    sb.kill()
```

The command prints `Hello from the sandbox!`, and `sb.kill()` releases the instance. At a standard regional endpoint, use the same command and file methods after calling `client.Sandbox.connect(...)` on an existing instance. [Connections and data operations (Chinese)](docs/data.md)

## Documentation and contributing

- [Build a template and start an instance](docs/template-to-sandbox.md) · [Templates](docs/template.md) · [Sandboxes](docs/sandbox.md) · [Snapshots](docs/snapshot.md) · [Volumes](docs/volume.md)
- [Teams](docs/team.md) · [API keys](docs/api-key.md) · [Quotas](docs/quota.md) · [Custom domains](docs/custom-domain.md) · [Resource groups](docs/resource-group.md)
- [Metrics](docs/metrics.md) · [Usage](docs/resource-usage.md) · [Client options](docs/client-options.md) · [Pagination](docs/pagination.md) · [Git](docs/git.md)
- [Control methods, parameters and return values (Chinese)](docs/control.md)
- [Preview migration, by operation (Chinese)](docs/versions.md)
- [SDK user guide (Chinese)](docs/README.md) · [RAM credentials and permissions (Chinese)](docs/configuration.md)
- [Commands, files, and terminals (Chinese)](docs/data.md) · [Select a data-plane plugin (Chinese)](docs/client-options.md#为沙箱选择数据面插件)
- [Check instance state and readiness (Chinese)](docs/sandbox-states.md)
- [Report an issue](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/issues) · [Contributing guide](CONTRIBUTING.md)

The Agent Sandbox developer tools group on DingTalk uses group number `213605001586`. [Join the group](https://qr.dingtalk.com/action/joingroup?code=v1,k1,LSusypYdoGm4U0xoz1p1QSlgoBHeoi/kgpsl4uQ8qus=&_dt_no_comment=1&origin=1) · [Group QR code](docs/assets/dingtalk-group.jpg)

## License

Licensed under [Apache-2.0](LICENSE).
