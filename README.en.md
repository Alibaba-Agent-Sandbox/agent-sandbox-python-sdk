# Agent Sandbox Python SDK

[简体中文](README.md)

Create an Alibaba Cloud Agent Sandbox from a ready template to run commands, work with files, or open a terminal from Python. Use `client.Sandbox` for synchronous code and `client.AsyncSandbox` for asynchronous code.

The `0.0.1` candidate targets the Alibaba Cloud Sandbox `2026-12-15` control API. Confirm availability in your region. On December 5, 2026, the Hangzhou endpoint returned HTTP 400 `InvalidVersion` for a team list request using that API version. The preview on `main` supports the current Express service. [Preview SDK](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/tree/main)

## Install the candidate from source

Use Python 3.10 or later. Run these commands in Bash from the candidate source directory containing `pyproject.toml`. The last line prints the installed package version, `0.0.1`. [Candidate source](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/tree/feat/target-openapi-20261215) · [Candidate pull request](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/pull/19)

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install .
python -c "import agent_sandbox_sdk; print(agent_sandbox_sdk.__version__)"
```

## Create a sandbox from a template and run a command

Set `SANDBOX_POP_ENDPOINT` to the hostname of a regional endpoint serving this API version, `SANDBOX_TEAM_ID` to your Team ID, and `SANDBOX_TEMPLATE_ID` to a ready template available to that Team. Configure a RAM identity with permission to create and delete sandboxes for that Team using the Alibaba Cloud credential chain. [Python credential configuration](https://help.aliyun.com/zh/sdk/developer-reference/v2-manage-python-access-credentials)

After the program prints the new sandbox ID, obtain that instance’s envd version and HTTPS origin (scheme, hostname and optional port) from the platform and enter them at the prompts. The control API returns the instance access token. The SDK uses it together with the version and origin to bind the data connection. The example sets a 600-second sandbox lifetime.

```python
import os

from agent_sandbox_sdk import AgentSandbox

client = AgentSandbox(endpoint=os.environ["SANDBOX_POP_ENDPOINT"])
sandbox = client.Sandbox.create(
    team_id=os.environ["SANDBOX_TEAM_ID"],
    template_id=os.environ["SANDBOX_TEMPLATE_ID"],
    timeout=600,
)
try:
    print("Sandbox ID:", sandbox.sandbox_id, flush=True)
    envd_version = input("envd version for this Sandbox ID: ").strip()
    envd_url = input("envd HTTPS origin for this Sandbox ID: ").strip()
    connected = client.Sandbox(
        connection=sandbox.result, envd_version=envd_version, envd_url=envd_url,
    )
    result = connected.commands.run("printf 'Hello from the sandbox!\\n'")
    print(result.stdout, end="")
finally:
    sandbox.kill()
```

Once connected, the program runs `printf` inside the sandbox and writes its standard output to your terminal. The `finally` block releases the instance. This create-to-command example still awaits a successful response from the target control API in Hangzhou. [Connections and instance data methods (Chinese)](docs/data.md)

All 46 control methods use RAM credentials. The native Alibaba Cloud POP APIs manage custom domains, resource groups and tags, and expose metrics and resource usage. [Native POP operations by task (Chinese)](docs/versions.md#自定义域名资源治理和监控)

## Documentation and contributing

- [Control methods, parameters and return values (Chinese)](docs/control.md)
- [Preview migration, by operation (Chinese)](docs/versions.md)

- [SDK user guide (Chinese)](docs/README.md)
- [Commands, files, and terminals (Chinese)](docs/data.md)
- [Sandbox state and envd health (Chinese)](docs/sandbox-states.md)
- [Report an issue](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/issues) · [Contributing guide](CONTRIBUTING.md)

The Agent Sandbox developer tools group on DingTalk uses group number `213605001586`. [Join the group](https://qr.dingtalk.com/action/joingroup?code=v1,k1,LSusypYdoGm4U0xoz1p1QSlgoBHeoi/kgpsl4uQ8qus=&_dt_no_comment=1&origin=1) · [Group QR code](docs/assets/dingtalk-group.jpg)

## License

Licensed under [Apache-2.0](LICENSE).
