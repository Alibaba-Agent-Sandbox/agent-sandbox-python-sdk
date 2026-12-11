# Agent Sandbox Python SDK

[English](README.en.md)

在 Python 应用中用已就绪的模板创建阿里云 Agent Sandbox 实例，运行命令、读写文件或使用终端。同步与异步入口分别是 `client.Sandbox` 和 `client.AsyncSandbox`。

`0.0.1` 候选 SDK 面向阿里云 Sandbox `2026-12-15` 控制 API。若地域返回 `InvalidVersion`，请使用 `main` 分支的 preview。[Preview SDK](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/tree/main)

## 从候选源码安装

使用 Python 3.10 或更高版本。在 Bash 中运行以下命令，安装后会打印 `0.0.1`。[候选源码](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/tree/0.0.1)

```bash
git clone --branch 0.0.1 --single-branch https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk.git
cd agent-sandbox-python-sdk
python3 -m venv .venv
source .venv/bin/activate
python -m pip install .
python -c "import agent_sandbox_sdk; print(agent_sandbox_sdk.__version__)"
```

## 从模板创建 Sandbox 并运行命令

准备一个已就绪、安装了 Python 3 的二代 Linux 模板，并配置有权在该 Team 创建和删除实例的 RAM 身份。将地域服务端点、Team ID、模板 ID 分别设为 `SANDBOX_POP_ENDPOINT`、`SANDBOX_TEAM_ID`、`SANDBOX_TEMPLATE_ID`。[阿里云 Python 凭据配置](https://help.aliyun.com/zh/sdk/developer-reference/v2-manage-python-access-credentials)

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

命令输出 `Hello from the sandbox!`，`sb.kill()` 释放实例。在标准地域地址上，用 `client.Sandbox.connect(...)` 连接已有实例后，也可直接运行命令或读写文件。[连接与数据操作](docs/data.md)

## 文档与贡献

- [控制方法、参数与返回值](docs/control.md)
- [按方法从 preview 迁移](docs/versions.md)
- [SDK 使用指南](docs/README.md) · [RAM 凭据与权限](docs/configuration.md)
- [命令、文件与终端](docs/data.md)
- [判断实例是否已终止或可以执行命令](docs/sandbox-states.md)
- [提交问题](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/issues) · [贡献指南](CONTRIBUTING.md)

钉钉「Agent Sandbox 开发者工具交流群」群号为 `213605001586`。[加入开发者群](https://qr.dingtalk.com/action/joingroup?code=v1,k1,LSusypYdoGm4U0xoz1p1QSlgoBHeoi/kgpsl4uQ8qus=&_dt_no_comment=1&origin=1) · [入群二维码](docs/assets/dingtalk-group.jpg)

## 许可证

本项目采用 [Apache-2.0 许可证](LICENSE)。
