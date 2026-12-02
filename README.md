# Agent Sandbox Python SDK

用 Python 管理阿里云 Agent Sandbox 资源，并通过实例的 `commands`、`files` 和 `pty` 操作沙箱。同步使用 `client.Sandbox`，异步使用 `client.AsyncSandbox`。

从源码安装需要 Python 3.10 或更高版本：

```bash
python -m pip install .
```

配置有权读取 Team 的阿里云凭据后，可从当前地域读取第一页：

```python
from agent_sandbox_sdk import AgentSandbox

client = AgentSandbox(endpoint="sandbox.cn-hangzhou.aliyuncs.com")
page = client.Team.list(page_size=10)
for team in page.next_items():
    print(team.team_name)
```

`main` 提供对接现行服务的 `0.0.1-preview`（Python 软件包版本为 `0.0.1rc0`）。`0.0.1` 分支使用目标 Template／Sandbox 控制接口，需要已部署对应合同的服务端点。可用操作和实例连接前提见[使用指南](docs/README.md)，命令、文件和终端的行为见[数据接口](docs/data.md)。

[两个版本的差异与迁移](docs/versions.md) · [查询状态与 envd 健康](docs/sandbox-states.md)

[贡献说明](CONTRIBUTING.md) · [工程记录](.agents/README.md)
