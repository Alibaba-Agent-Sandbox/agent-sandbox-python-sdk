# Agent Sandbox Python SDK

[简体中文](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/main/README.md)

Create an Alibaba Cloud Agent Sandbox Express instance from a template, then run commands, work with files, or open a terminal inside it. Use `client.Sandbox` for synchronous calls or `client.AsyncSandbox` for asynchronous calls.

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

## Create a sandbox from a template and run Python

For a first run, use the `base` template. To create your own, select your team in the Hangzhou region of the Express console and open **Sandbox Templates → Create Template**. Enter a template name, select the runtime and resource configuration, choose the **Base Runtime** public image, and submit. When the build status is **Ready**, copy the template ID from **Basic Information** on its details page and set it as `SANDBOX_TEMPLATE_ID`. [Create a template in the console](https://help.aliyun.com/en/agent-sandbox/console-management-custom-templates)

Ask the administrator of your team in Hangzhou for the team ID and an API key for that team. Set them as `SANDBOX_TEAM_ID` and `SANDBOX_API_KEY`, respectively. Save the code below as `hello_sandbox.py` and run `python hello_sandbox.py` in your activated virtual environment. [Credential setup (Chinese)](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/main/docs/configuration.md#配置-team-api-key)

```python
import os

from agent_sandbox_sdk import AgentSandbox

team_id = os.environ["SANDBOX_TEAM_ID"]
client = AgentSandbox(
    endpoint="sandbox.cn-hangzhou.aliyuncs.com",
    api_key=os.environ["SANDBOX_API_KEY"],
    api_key_team_id=team_id,
)
sandbox = client.Sandbox.create(
    team_id=team_id,
    template_id=os.environ.get("SANDBOX_TEMPLATE_ID", "base"),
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
- [Preview methods, parameters, and observed behavior (Chinese)](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/main/docs/preview-methods.md) · [Runnable examples](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/main/examples/README.md)
- [Commands, files, and terminals (Chinese)](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/main/docs/data.md)
- [Sandbox state and envd health (Chinese)](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/main/docs/sandbox-states.md)
- [Report an issue](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/issues) · [Contributing guide](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/main/CONTRIBUTING.md)

The Agent Sandbox developer tools group on DingTalk uses group number `213605001586`. [Join the group](https://qr.dingtalk.com/action/joingroup?code=v1,k1,LSusypYdoGm4U0xoz1p1QSlgoBHeoi/kgpsl4uQ8qus=&_dt_no_comment=1&origin=1) · [Group QR code](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/main/docs/assets/dingtalk-group.jpg)

## License

This project is licensed under the [Apache License 2.0](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/main/LICENSE).
