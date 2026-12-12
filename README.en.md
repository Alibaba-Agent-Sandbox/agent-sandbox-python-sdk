# Agent Sandbox Python SDK

[简体中文](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/main/README.md)

Create an Alibaba Cloud Agent Sandbox Express instance from a template, then run commands, work with files, or open a terminal inside it. Use `client.Sandbox` for synchronous calls or `client.AsyncSandbox` for asynchronous calls.

## Install from source

The SDK requires Python 3.10 or later. The installation commands below use Git and Bash.

```bash
git clone --branch main --single-branch https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk.git
cd agent-sandbox-python-sdk
python3 -m venv .venv
source .venv/bin/activate
python -m pip install .
python -c "import agent_sandbox_sdk; print(agent_sandbox_sdk.__version__)"
```

The last command prints the installed version, `0.0.1rc0`.

## Create a sandbox from a template and run Python

Set `SANDBOX_TEAM_ID` to your Hangzhou team ID. The example uses `base` by default. To use your own template, set `SANDBOX_TEMPLATE_ID` to the ID of a ready Linux template in your team that includes Python 3. [Create a template in Python (Chinese)](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/main/docs/preview-methods.md#templatecreate) · [Console instructions](https://help.aliyun.com/en/agent-sandbox/console-management-custom-templates)

Set `SANDBOX_API_KEY` if you already have a team API key. You can also use a RAM identity with permission to find and retrieve the team's single active, unexpired key. Save the code as `hello_sandbox.py` and run `python hello_sandbox.py`. [Credentials and permissions (Chinese)](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/main/docs/configuration.md)

Set client defaults and override timeouts, proxies, retries, logging, or credentials for one call. [Per-call options (Chinese)](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/main/docs/client-options.md#设置客户端默认值和单次覆盖)

```python
import os

from agent_sandbox_sdk import AgentSandbox

team_id = os.environ["SANDBOX_TEAM_ID"]
api_key = os.environ.get("SANDBOX_API_KEY") or None
client = AgentSandbox(
    endpoint="sandbox.cn-hangzhou.aliyuncs.com",
    api_key=api_key,
    api_key_team_id=team_id if api_key else None,
)
sandbox = client.Sandbox.create(
    team_id=team_id,
    template_id=os.environ.get("SANDBOX_TEMPLATE_ID") or "base",
    timeout=120,
)
try:
    sandbox.files.write("/tmp/hello.py", 'print("Hello from the sandbox!")\n')
    result = sandbox.commands.run("python3 /tmp/hello.py")
    print(result.stdout, end="")
finally:
    sandbox.kill()
```

Output

```text
Hello from the sandbox!
```

`sandbox.kill()` releases the instance created by the example. You can reuse a custom template or delete it from the console when you are done.

## Documentation and contributing

- [SDK user guide (Chinese)](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/main/docs/README.md)
- [Preview methods, parameters, and observed behavior (Chinese)](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/main/docs/preview-methods.md)
- [Credentials and permissions (Chinese)](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/main/docs/configuration.md)
- [Choose CPU and memory for a multi-size template (Chinese)](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/main/docs/template-profiles.md)
- [Commands, files, and terminals (Chinese)](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/main/docs/data.md)
- [Check whether a sandbox has stopped or can run commands (Chinese)](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/main/docs/sandbox-states.md)
- [Runnable examples (Chinese)](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/main/examples/README.md)
- [Report an issue](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/issues) · [Contributing guide](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/main/CONTRIBUTING.md)

The Agent Sandbox developer tools group on DingTalk uses group number `213605001586`. [Join the group](https://qr.dingtalk.com/action/joingroup?code=v1,k1,LSusypYdoGm4U0xoz1p1QSlgoBHeoi/kgpsl4uQ8qus=&_dt_no_comment=1&origin=1) · [Group QR code](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/main/docs/assets/dingtalk-group.jpg)

## License

This project is licensed under the [Apache License 2.0](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/main/LICENSE).
