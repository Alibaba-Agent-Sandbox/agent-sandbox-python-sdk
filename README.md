# Agent Sandbox Python SDK

[English](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/main/README.en.md)

用 Python 从模板创建阿里云 Agent Sandbox 极速版实例，在沙箱中运行命令、读写文件或使用终端。SDK 提供同步入口 `client.Sandbox` 和异步入口 `client.AsyncSandbox`。

## 从源码安装

SDK 需要 Python 3.10 或更高版本。下列安装命令使用 Git 和 Bash。

```bash
git clone --branch main --single-branch https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk.git
cd agent-sandbox-python-sdk
python3 -m venv .venv
source .venv/bin/activate
python -m pip install .
python -c "import agent_sandbox_sdk; print(agent_sandbox_sdk.__version__)"
```

安装成功后会打印 `0.0.1rc0`。

## 从模板创建沙箱并运行 Python

将杭州 Team 的 ID 设为 `SANDBOX_TEAM_ID`。示例默认使用 `base`。如要使用自己的模板，将该 Team 中已就绪且包含 Python 3 的 Linux 模板 ID 设为 `SANDBOX_TEMPLATE_ID`。[用 Python 创建模板](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/main/docs/preview-methods.md#templatecreate) · [控制台创建模板](https://help.aliyun.com/zh/agent-sandbox/console-management-custom-templates)

已有 Team API Key 时，将其设为 `SANDBOX_API_KEY`。也可以配置有权查询并读取该 Team 唯一有效 Key 的 RAM 身份。将代码保存为 `hello_sandbox.py`，运行 `python hello_sandbox.py`。[凭据与权限](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/main/docs/configuration.md)

配置超时、代理、重试、日志以及单次调用的凭据。 [单次覆盖示例](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/main/docs/client-options.md#设置客户端默认值和单次覆盖)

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

输出

```text
Hello from the sandbox!
```

`sandbox.kill()` 释放本次创建的实例。自建模板可以复用，用完后可在控制台删除。

## 文档与贡献

- [SDK 使用指南](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/main/docs/README.md)
- [Preview 方法、参数与实际返回](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/main/docs/preview-methods.md)
- [凭据与权限](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/main/docs/configuration.md)
- [创建多规格模板并选择实例的 CPU 和内存](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/main/docs/template-profiles.md)
- [命令、文件与终端](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/main/docs/data.md)
- [判断实例是否已终止或可以执行命令](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/main/docs/sandbox-states.md)
- [可运行示例](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/main/examples/README.md)
- [提交问题](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/issues) · [贡献指南](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/main/CONTRIBUTING.md)

钉钉「Agent Sandbox 开发者工具交流群」群号为 `213605001586`。[加入开发者群](https://qr.dingtalk.com/action/joingroup?code=v1,k1,LSusypYdoGm4U0xoz1p1QSlgoBHeoi/kgpsl4uQ8qus=&_dt_no_comment=1&origin=1) · [入群二维码](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/main/docs/assets/dingtalk-group.jpg)

## 许可证

本项目采用 [Apache License 2.0](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/main/LICENSE)。
