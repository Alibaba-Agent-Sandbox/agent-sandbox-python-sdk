# Agent Sandbox Python SDK

[English](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/0.0.1/README.en.md)

用 Python 从模板创建阿里云 Agent Sandbox 实例，运行命令、读写文件和使用终端。SDK 提供同步入口 `client.Sandbox` 和异步入口 `client.AsyncSandbox`。

## 从源码安装

需要 Git 和 Python 3.10 或更高版本。以下命令适用于 macOS 和 Linux 的 Bash 环境。

```bash
git clone --branch 0.0.1 --single-branch https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk.git
cd agent-sandbox-python-sdk
python3 -m venv .venv
source .venv/bin/activate
python -m pip install .
python -c "import agent_sandbox_sdk; print(agent_sandbox_sdk.__version__)"
```

最后一行在本地导入 SDK，并打印已安装的包版本 `0.0.1`。这一步无需云凭据。

## 从模板创建实例并运行命令

准备一个可用的二代 Linux 模板，并配置有权在该 Team 创建、连接和删除 Sandbox 的阿里云 RAM 身份。将地域服务端点、Team ID、模板 ID 分别设为 `SANDBOX_POP_ENDPOINT`、`SANDBOX_TEAM_ID`、`SANDBOX_TEMPLATE_ID`。在杭州，使用此版本查询实例列表曾返回 `InvalidAction.NotFound`。运行前请确认所选地域已开放相应的 Sandbox 接口。[配置 RAM 凭据](https://help.aliyun.com/zh/sdk/developer-reference/v2-manage-python-access-credentials)

此版本的创建结果可直接用于管理实例。要在实例里执行命令，还需知道该实例的 envd 版本和 HTTPS 地址。下面的示例打印实例 ID，方便你确认并输入这两项信息。[命令和文件的连接设置](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/0.0.1/docs/data.md)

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

命令成功时会打印 `Hello from the sandbox!`。`finally` 会释放本次创建的实例。

## 文档与贡献

- [SDK 使用指南](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/0.0.1/docs/README.md)
- [命令、文件与终端](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/0.0.1/docs/data.md)
- [判断实例是否已终止或可以运行命令](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/0.0.1/docs/sandbox-states.md)
- [从 preview 升级的方法差异](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/0.0.1/docs/versions.md)
- [提交问题](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/issues) · [贡献指南](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/0.0.1/CONTRIBUTING.md)

钉钉「Agent Sandbox 开发者工具交流群」群号为 `213605001586`。[加入开发者群](https://qr.dingtalk.com/action/joingroup?code=v1,k1,LSusypYdoGm4U0xoz1p1QSlgoBHeoi/kgpsl4uQ8qus=&_dt_no_comment=1&origin=1) · [入群二维码](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/0.0.1/docs/assets/dingtalk-group.jpg)

## 许可证

本项目采用 [Apache License 2.0](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/0.0.1/LICENSE)。
