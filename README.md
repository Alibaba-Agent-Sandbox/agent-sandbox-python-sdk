# Agent Sandbox Python SDK

[English](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/main/README.en.md)

用 Python 从模板创建阿里云 Agent Sandbox 极速版实例，在沙箱中运行命令、读写文件或使用终端。SDK 提供同步入口 `client.Sandbox` 和异步入口 `client.AsyncSandbox`。

## 从源码安装

需要 Git 和 Python 3.10 或更高版本。以下命令适用于 macOS 和 Linux 的 Bash 环境。

```bash
git clone --branch main --single-branch https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk.git
cd agent-sandbox-python-sdk
python3 -m venv .venv
source .venv/bin/activate
python -m pip install .
python -c "import agent_sandbox_sdk; print(agent_sandbox_sdk.__version__)"
```

最后一行在本地导入 SDK，并打印已安装的包版本 `0.0.1rc0`。这一步无需云凭据。

## 从模板创建沙箱并运行 Python

选择目标 Team 中已就绪、安装了 Python 3 的二代 Linux 模板，将模板 ID 设为环境变量 `SANDBOX_TEMPLATE_ID`。如果还没有模板，可用 SDK 或极速版控制台从带有 Python 3 的镜像创建，等状态变为就绪后复制 ID。[用 Python 创建模板](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/main/docs/preview-methods.md#templatecreate) · [控制台创建模板](https://help.aliyun.com/zh/agent-sandbox/console-management-custom-templates)

向管理员获取杭州目标 Team 的 ID 和 API Key，分别设为 `SANDBOX_TEAM_ID` 和 `SANDBOX_API_KEY`。将下面的代码保存为 `hello_sandbox.py`，在已激活的虚拟环境中运行 `python hello_sandbox.py`。[凭据配置](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/main/docs/configuration.md#配置-team-api-key)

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
    template_id=os.environ["SANDBOX_TEMPLATE_ID"],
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
- [Preview 方法、参数与实际返回](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/main/docs/preview-methods.md) · [可运行示例](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/main/examples/README.md)
- [命令、文件与终端](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/main/docs/data.md)
- [判断实例是否已终止或可以执行命令](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/main/docs/sandbox-states.md)
- [提交问题](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/issues) · [贡献指南](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/main/CONTRIBUTING.md)

钉钉「Agent Sandbox 开发者工具交流群」群号为 `213605001586`。[加入开发者群](https://qr.dingtalk.com/action/joingroup?code=v1,k1,LSusypYdoGm4U0xoz1p1QSlgoBHeoi/kgpsl4uQ8qus=&_dt_no_comment=1&origin=1) · [入群二维码](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/main/docs/assets/dingtalk-group.jpg)

## 许可证

本项目采用 [Apache License 2.0](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/main/LICENSE)。
