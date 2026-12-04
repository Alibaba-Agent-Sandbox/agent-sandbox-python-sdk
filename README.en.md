# Agent Sandbox Python SDK

[简体中文](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/0.0.1/README.md)

Manage Alibaba Cloud Agent Sandbox resources in Python. Connect with `client.Sandbox` or `client.AsyncSandbox` to run commands, read and write files, and open a terminal through `commands`, `files`, and `pty`.

This **`0.0.1`** branch targets the Alibaba Cloud Sandbox control API dated `2026-12-15`. All resource operations require an endpoint that implements that API version. Confirm regional availability before switching. For the current Express service, use [`0.0.1-preview` on `main`](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/tree/main).

## Install from source

Use Git and Python 3.10 or later. The following commands run in Bash on macOS or Linux.

```bash
git clone --branch 0.0.1 --single-branch https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk.git
cd agent-sandbox-python-sdk
python3 -m venv .venv
source .venv/bin/activate
python -m pip install .
python -c "import agent_sandbox_sdk; print(agent_sandbox_sdk.__version__)"
```

The last command imports the SDK locally and prints the installed package version, `0.0.1`. It runs without cloud credentials.

## List teams

Set `SANDBOX_POP_ENDPOINT` to the hostname of a regional endpoint that supports the target API. This example reads one page of teams. Before starting Python, configure an Alibaba Cloud RAM identity permitted to call `sandbox:ListTeams`. The Alibaba Cloud credential chain supports roles and temporary STS credentials. [Python credential configuration (Chinese)](https://help.aliyun.com/zh/sdk/developer-reference/v2-manage-python-access-credentials)

```python
import os

from agent_sandbox_sdk import AgentSandbox

client = AgentSandbox(endpoint=os.environ["SANDBOX_POP_ENDPOINT"])
teams = client.Team.list(max_results=10).next_items()
print(f"{len(teams)} team(s)")
for team in teams:
    print(team.name)
```

`next_items()` fetches the first page. The example prints the number of teams on that page and their names. An identity with no visible teams may receive an empty page.

All 51 public control operations use RAM credentials. Team names are available as `team.name`. After creating or connecting to an instance through the new APIs, commands and file operations also require its envd token and a runtime version and URL confirmed for that instance by the deployment operator. [Version differences and migration (Chinese)](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/0.0.1/docs/versions.md)

## Documentation and contributing

- [Control methods, parameters and return values (Chinese)](docs/control.md)
- [Preview migration, by operation (Chinese)](docs/versions.md)

- [SDK user guide (Chinese)](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/0.0.1/docs/README.md)
- [Commands, files, and terminals (Chinese)](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/0.0.1/docs/data.md)
- [Sandbox state and envd health (Chinese)](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/0.0.1/docs/sandbox-states.md)
- [Report an issue](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/issues) · [Contributing guide](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/0.0.1/CONTRIBUTING.md)

The Agent Sandbox developer tools group on DingTalk uses group number `213605001586`. [Join the group](https://qr.dingtalk.com/action/joingroup?code=v1,k1,LSusypYdoGm4U0xoz1p1QSlgoBHeoi/kgpsl4uQ8qus=&_dt_no_comment=1&origin=1) · [Group QR code](docs/assets/dingtalk-group.jpg)

## License

Licensed under [Apache-2.0](LICENSE).
