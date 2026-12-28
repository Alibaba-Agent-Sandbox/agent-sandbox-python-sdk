# Agent Sandbox Python SDK

[简体中文](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/v0.0.1-preview.2/README.md)

Create an Alibaba Cloud Agent Sandbox Express instance from a template, then run commands, work with files, or open a terminal inside it. Use `client.Sandbox` for synchronous calls or `client.AsyncSandbox` for asynchronous calls.

Start with the [quickstart](#create-a-sandbox-from-a-template-and-run-python), or open the [Template guide](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/v0.0.1-preview.2/docs/template.md) or [Sandbox guide](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/v0.0.1-preview.2/docs/sandbox.md) for method parameters and examples. The linked SDK guides are in Chinese.

[Configure AccessKey, STS, or a Team API key (Chinese)](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/v0.0.1-preview.2/docs/configuration.md) · [Build a template and run a sandbox (Chinese)](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/v0.0.1-preview.2/docs/template-to-sandbox.md)

## Install from source

The SDK requires Python 3.10 or later. These commands use Git and Bash to install the fixed `v0.0.1-preview.2` tag in a new virtual environment.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install "agent-sandbox-python-sdk @ git+https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk.git@v0.0.1-preview.2"
python -c "import agent_sandbox_sdk; print(agent_sandbox_sdk.__version__)"
```

The installed Python package reports version `0.0.1rc2`. To run the full examples, [check out the source at the same tag](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/v0.0.1-preview.2/examples/README.md).

[Connect over PrivateLink](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/v0.0.1-preview.2/docs/configuration.md#通过-privatelink-从-vpc-访问实例) · [Recover from a creation timeout](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/v0.0.1-preview.2/docs/sandbox.md#创建超时或断连后查找实例) · [Run a command before deletion](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/v0.0.1-preview.2/docs/template.md#配置销毁前的钩子) · [Manage teams, API keys, quotas, resource groups, and cloud metrics](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/v0.0.1-preview.2/docs/README.md#管理团队和云资源). These guides are in Chinese.

## Create a sandbox from a template and run Python

For a first run, follow the [credential setup guide (Chinese)](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/v0.0.1-preview.2/docs/configuration.md) to obtain a Team ID, configure credentials, and make a read-only check. Creating a template from an image with `Template.create` requires RAM credentials; starting an instance from an existing template can use that Team’s API key directly.

Set `SANDBOX_TEAM_ID` to your team ID. The example defaults to Hangzhou. Set `SANDBOX_ENDPOINT` to the regional POP endpoint to change regions. The example uses `base` by default. To use your own template, set `SANDBOX_TEMPLATE_ID` to the ID of a ready Linux template in your team that includes Python 3. [Create a template in Python (Chinese)](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/v0.0.1-preview.2/docs/template.md#templatecreate) · [Console instructions](https://help.aliyun.com/en/agent-sandbox/console-management-custom-templates)

If you have a Team API key, set `SANDBOX_API_KEY` to its value. You can also use a RAM identity with permission to find and read the team's only active, unexpired key. If your app already has an AccessKey pair, [create a credential and pass `credential=cred` (Chinese)](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/v0.0.1-preview.2/docs/configuration.md#配置-ram-凭据) without setting credential environment variables.

Save the code as `hello_sandbox.py` and run `python hello_sandbox.py`.

```python
import os

from agent_sandbox_sdk import AgentSandbox

team_id = os.environ["SANDBOX_TEAM_ID"]
api_key = os.environ.get("SANDBOX_API_KEY") or None
client = AgentSandbox(
    endpoint=os.getenv("SANDBOX_ENDPOINT") or "sandbox.cn-hangzhou.aliyuncs.com",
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

[Browse all SDK guides](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/v0.0.1-preview.2/docs/README.md) · [Run the examples](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/v0.0.1-preview.2/examples/README.md)

| Task | Guide |
| --- | --- |
| Create a template, check its build, or choose CPU and memory | [Templates](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/v0.0.1-preview.2/docs/template.md) · [Multi-size templates](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/v0.0.1-preview.2/docs/template.md#用同一个模板启动不同规格的实例) |
| Start, reconnect to, pause, or release an instance | [Sandboxes](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/v0.0.1-preview.2/docs/sandbox.md) · [States](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/v0.0.1-preview.2/docs/sandbox.md#sandbox-状态) · [Snapshots](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/v0.0.1-preview.2/docs/snapshot.md) |
| Work inside an instance | [Commands](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/v0.0.1-preview.2/docs/commands.md) · [Files](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/v0.0.1-preview.2/docs/files.md) · [Interactive terminals](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/v0.0.1-preview.2/docs/pty.md) · [Git](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/v0.0.1-preview.2/docs/git.md) |
| Set up access or investigate a failed call | [Credentials and RAM permissions](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/v0.0.1-preview.2/docs/configuration.md) · [Client options](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/v0.0.1-preview.2/docs/client-options.md) · [Request IDs](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/v0.0.1-preview.2/docs/preview-methods.md#读取请求-id-和公共响应信息) |

[Report an issue](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/issues) · [Contributing](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/v0.0.1-preview.2/CONTRIBUTING.md)

The Agent Sandbox developer tools group on DingTalk uses group number `213605001586`. [Join the group](https://qr.dingtalk.com/action/joingroup?code=v1,k1,LSusypYdoGm4U0xoz1p1QSlgoBHeoi/kgpsl4uQ8qus=&_dt_no_comment=1&origin=1) · [Group QR code](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/v0.0.1-preview.2/docs/assets/dingtalk-group.jpg)

## License

This project is licensed under the [Apache License 2.0](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/v0.0.1-preview.2/LICENSE).
