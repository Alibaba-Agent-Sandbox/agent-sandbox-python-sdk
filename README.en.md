# Agent Sandbox Python SDK

[简体中文](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/0.0.1/README.md)

Create an Alibaba Cloud Agent Sandbox instance from a template, run commands, transfer files, and open a terminal. Use `client.Sandbox` for synchronous calls and `client.AsyncSandbox` for asynchronous calls.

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

## Create a sandbox and run a command

Use a ready second-generation Linux template and an Alibaba Cloud RAM identity with permission to create, connect to, and delete sandboxes in its team. Set `SANDBOX_POP_ENDPOINT`, `SANDBOX_TEAM_ID`, and `SANDBOX_TEMPLATE_ID` to the regional service endpoint, team ID, and template ID. In Hangzhou, listing sandboxes with this version has returned `InvalidAction.NotFound`. Confirm that the Sandbox APIs used by this version are available in your region before running the example. [Configure RAM credentials](https://help.aliyun.com/zh/sdk/developer-reference/v2-manage-python-access-credentials)

You can manage the instance as soon as creation succeeds. To run a command, this version also requires the instance's envd version and HTTPS URL. The example prints the instance ID so you can identify its connection details before entering them. [Connect to commands and files (Chinese)](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/0.0.1/docs/data.md)

```python
import os

from agent_sandbox_sdk import AgentSandbox

client = AgentSandbox(endpoint=os.environ["SANDBOX_POP_ENDPOINT"])
sb = client.Sandbox.create(
    team_id=os.environ["SANDBOX_TEAM_ID"],
    template_id=os.environ["SANDBOX_TEMPLATE_ID"],
    timeout=600,
)
try:
    print(sb.sandbox_id)
    data = client.Sandbox(
        connection=sb.result,
        envd_version=input("envd version: ").strip(),
        envd_url=input("envd HTTPS URL: ").strip(),
    )
    result = data.commands.run("printf 'Hello from the sandbox!'")
    print(result.stdout)
finally:
    sb.kill()
```

On success the command prints `Hello from the sandbox!`. The `finally` block releases the instance.

## Documentation and contributing

- [SDK user guide (Chinese)](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/0.0.1/docs/README.md)
- [Commands, files, and terminals (Chinese)](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/0.0.1/docs/data.md)
- [Check whether a sandbox has stopped or can run commands (Chinese)](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/0.0.1/docs/sandbox-states.md)
- [Method changes when upgrading from preview (Chinese)](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/0.0.1/docs/versions.md)
- [Report an issue](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/issues) · [Contributing guide](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/0.0.1/CONTRIBUTING.md)

The Agent Sandbox developer tools group on DingTalk uses group number `213605001586`. [Join the group](https://qr.dingtalk.com/action/joingroup?code=v1,k1,LSusypYdoGm4U0xoz1p1QSlgoBHeoi/kgpsl4uQ8qus=&_dt_no_comment=1&origin=1) · [Group QR code](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/0.0.1/docs/assets/dingtalk-group.jpg)

## License

This project uses the [Apache License 2.0](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/0.0.1/LICENSE).
