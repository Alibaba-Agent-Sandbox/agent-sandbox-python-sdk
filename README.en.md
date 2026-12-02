# Agent Sandbox Python SDK

[简体中文](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/0.0.1/README.md)

Manage Alibaba Cloud Agent Sandbox resources in Python. Connect with `client.Sandbox` or `client.AsyncSandbox` to run commands, read and write files, and open a terminal through `commands`, `files`, and `pty`.

This **`0.0.1`** branch targets endpoints that implement the new Template and Sandbox control APIs. Confirm availability in your region with the service provider. For the current Express service, use [`0.0.1-preview` on `main`](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/tree/main).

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

All resource control operations in this version use RAM credentials. After creating or connecting to an instance through the new APIs, commands and file operations also require its envd token and a runtime version and URL confirmed for that instance by the deployment operator. [Version differences and migration (Chinese)](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/0.0.1/docs/versions.md)

## Documentation and contributing

- [SDK user guide (Chinese)](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/0.0.1/docs/README.md)
- [Commands, files, and terminals (Chinese)](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/0.0.1/docs/data.md)
- [Sandbox state and envd health (Chinese)](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/0.0.1/docs/sandbox-states.md)
- [Report an issue](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/issues) · [Contributing guide](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/0.0.1/CONTRIBUTING.md)

The Agent Sandbox developer tools group on DingTalk uses group number `213605001586`. [Join the group](https://qr.dingtalk.com/action/joingroup?code=v1,k1,LSusypYdoGm4U0xoz1p1QSlgoBHeoi/kgpsl4uQ8qus=&_dt_no_comment=1&origin=1) · [Group QR code](https://api.agent.run/api/v1/uploads/up-x2G9-QN8rwuTx_0CKHcNkw.jpg)

## License

This repository has not declared a project license.
