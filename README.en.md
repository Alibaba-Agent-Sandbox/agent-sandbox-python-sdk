# Agent Sandbox Python SDK

[简体中文](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/main/README.md)

Manage Alibaba Cloud Agent Sandbox resources in Python. Connect with `client.Sandbox` or `client.AsyncSandbox` to run commands, read and write files, and open a terminal through `commands`, `files`, and `pty`.

The `main` branch provides **`0.0.1-preview`** (package version `0.0.1rc0`) for the current Alibaba Cloud Agent Sandbox Express service. For endpoints that implement the new Template and Sandbox control APIs, see the [`0.0.1` branch](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/tree/0.0.1).

## Install from source

Use Git and Python 3.10 or later. The following commands run in Bash on macOS or Linux.

```bash
git clone --branch main --single-branch https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk.git
cd agent-sandbox-python-sdk
python3 -m venv .venv
source .venv/bin/activate
python -m pip install .
python -c "import agent_sandbox_sdk; print(agent_sandbox_sdk.__version__)"
```

The last command imports the SDK locally and prints the installed package version, `0.0.1rc0`. It runs without cloud credentials.

## List teams

This read-only example uses the team list endpoint in Hangzhou. Before starting Python, configure an Alibaba Cloud RAM identity permitted to call `sandbox:ListTeams`. The Alibaba Cloud credential chain supports roles and temporary STS credentials. [Python credential configuration (Chinese)](https://help.aliyun.com/zh/sdk/developer-reference/v2-manage-python-access-credentials)

```python
from agent_sandbox_sdk import AgentSandbox

client = AgentSandbox(endpoint="sandbox.cn-hangzhou.aliyuncs.com")
teams = client.Team.list(page_size=10).next_items()
print(f"{len(teams)} team(s)")
for team in teams:
    print(team.team_name)
```

`next_items()` fetches the first page. The example prints the number of teams on that page and their names. An identity with no visible teams may receive an empty page.

Sandbox control operations such as creating or connecting to an instance use a Team API key in this preview. Supply an existing key as `api_key` with its `api_key_team_id`. With RAM credentials alone, the SDK looks for a single active key whose value the service allows it to read in the selected team. Commands and file operations use the instance’s envd token. [Credentials and version differences (Chinese)](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/main/docs/versions.md)

To create an instance with this preview, supply the ID of an existing template available to the team. The five `Template` cloud operations and `Sandbox.allocate_l4_endpoint` raise `PreviewUnsupportedError` before sending a request. For `Template.list`, the error occurs when fetching the first page.

Use the corresponding Alibaba Cloud POP APIs directly to manage custom domains, resource groups and resource tags, or to query metrics and resource usage. [Native APIs and migration from earlier preview builds (Chinese)](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/main/docs/versions.md#preview-中的原生-pop-操作)

## Documentation and contributing

- [SDK user guide (Chinese)](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/main/docs/README.md)
- [Preview methods, parameters, and observed behavior (Chinese)](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/main/docs/preview-methods.md) · [Runnable examples](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/main/examples/README.md)
- [Commands, files, and terminals (Chinese)](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/main/docs/data.md)
- [Sandbox state and envd health (Chinese)](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/main/docs/sandbox-states.md)
- [Report an issue](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/issues) · [Contributing guide](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/main/CONTRIBUTING.md)

The Agent Sandbox developer tools group on DingTalk uses group number `213605001586`. [Join the group](https://qr.dingtalk.com/action/joingroup?code=v1,k1,LSusypYdoGm4U0xoz1p1QSlgoBHeoi/kgpsl4uQ8qus=&_dt_no_comment=1&origin=1) · [Group QR code](https://api.agent.run/api/v1/uploads/up-x2G9-QN8rwuTx_0CKHcNkw.jpg)

## License

This repository has not declared a project license.
