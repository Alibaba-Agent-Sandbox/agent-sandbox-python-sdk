# Agent Sandbox Python SDK

[简体中文](README.md)

Create an Alibaba Cloud Agent Sandbox from a ready template to run commands, work with files, or open a terminal from Python. Use `client.Sandbox` for synchronous code and `client.AsyncSandbox` for asynchronous code.

The `0.0.1` candidate targets the Alibaba Cloud Sandbox `2026-12-15` control API. Confirm availability in your region. The Hangzhou service has returned `InvalidVersion` when listing teams with this version. The preview on `main` supports the current Express service. [Preview SDK](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/tree/main)

## Install the candidate from source

Use Python 3.10 or later. Run these commands in Bash from the candidate source directory containing `pyproject.toml`. The last line prints the installed package version, `0.0.1`. [Candidate source](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/tree/feat/target-openapi-20261215)

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install .
python -c "import agent_sandbox_sdk; print(agent_sandbox_sdk.__version__)"
```

## Create a sandbox from a template and run a command

Use a ready second-generation Linux template with Python 3 and a RAM identity allowed to create and delete sandboxes in its team. Set `SANDBOX_POP_ENDPOINT`, `SANDBOX_TEAM_ID`, and `SANDBOX_TEMPLATE_ID` to the regional service endpoint, team ID, and template ID. [Configure Python credentials](https://help.aliyun.com/zh/sdk/developer-reference/v2-manage-python-access-credentials)

```python
import os

from agent_sandbox_sdk import AgentSandbox

client = AgentSandbox(endpoint=os.environ["SANDBOX_POP_ENDPOINT"])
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

On success the command prints `Hello from the sandbox!`. The `finally` block releases the instance. When using the standard regional endpoint, the SDK automatically queries the instance's envd version. After connecting to an existing instance with `client.Sandbox.connect(...)`, use the same command, file, and terminal methods. [Connections and data operations (Chinese)](docs/data.md)

## Documentation and contributing

- [Control methods, parameters and return values (Chinese)](docs/control.md)
- [Preview migration, by operation (Chinese)](docs/versions.md)
- [SDK user guide (Chinese)](docs/README.md)
- [Commands, files, and terminals (Chinese)](docs/data.md)
- [Check instance state and readiness (Chinese)](docs/sandbox-states.md)
- [Report an issue](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/issues) · [Contributing guide](CONTRIBUTING.md)

The Agent Sandbox developer tools group on DingTalk uses group number `213605001586`. [Join the group](https://qr.dingtalk.com/action/joingroup?code=v1,k1,LSusypYdoGm4U0xoz1p1QSlgoBHeoi/kgpsl4uQ8qus=&_dt_no_comment=1&origin=1) · [Group QR code](docs/assets/dingtalk-group.jpg)

## License

Licensed under [Apache-2.0](LICENSE).
