# Agent Sandbox Python SDK

[English](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/0.0.1/README.en.md)

在 Python 应用中管理阿里云 Agent Sandbox 资源，用 `client.Sandbox` 或 `client.AsyncSandbox` 连接实例，通过 `commands` 运行命令、`files` 读写文件、`pty` 使用终端。

本分支 **`0.0.1`** 面向阿里云 Sandbox `2026-12-15` 版控制 API。使用前请确认阿里云在所选地域已提供这一版本。连接现行极速版服务可使用 [`main` 分支的 `0.0.1-preview`](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/tree/main)。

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

## 查询团队

将 `SANDBOX_POP_ENDPOINT` 设置为阿里云提供该版本 API 的地域端点主机名。下面的只读示例获取一页团队。运行 Python 前，请配置可执行 `sandbox:ListTeams` 的阿里云 RAM 身份，可使用 SDK 官方凭据链支持的角色或临时 STS 凭据。[阿里云 Python 凭据配置](https://help.aliyun.com/zh/sdk/developer-reference/v2-manage-python-access-credentials)

```python
import os

from agent_sandbox_sdk import AgentSandbox

client = AgentSandbox(endpoint=os.environ["SANDBOX_POP_ENDPOINT"])
teams = client.Team.list(max_results=10).next_items()
print(f"{len(teams)} team(s)")
for team in teams:
    print(team.name)
```

`next_items()` 读取第一页。示例打印本页团队数和名称。当前身份没有可见团队时，服务可能返回空页。

SDK 提供的 46 个控制操作均使用 RAM 凭据。自定义域名、资源组、资源标签、指标与资源用量通过阿里云原生 POP API 管理或查询。运行命令和读写文件需要服务返回的实例令牌，以及平台确认的同一实例的 envd 版本和访问地址。[各项对应的 POP 操作](docs/versions.md#自定义域名资源治理和监控)

## 文档与贡献

- [控制方法、参数与返回值](docs/control.md)
- [按方法从 preview 迁移](docs/versions.md)

- [SDK 使用指南](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/0.0.1/docs/README.md)
- [命令、文件与终端](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/0.0.1/docs/data.md)
- [Sandbox 状态与 envd 健康检查](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/0.0.1/docs/sandbox-states.md)
- [提交问题](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/issues) · [贡献指南](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/0.0.1/CONTRIBUTING.md)

钉钉「Agent Sandbox 开发者工具交流群」群号为 `213605001586`。[加入开发者群](https://qr.dingtalk.com/action/joingroup?code=v1,k1,LSusypYdoGm4U0xoz1p1QSlgoBHeoi/kgpsl4uQ8qus=&_dt_no_comment=1&origin=1) · [入群二维码](docs/assets/dingtalk-group.jpg)

## 许可证

本项目采用 [Apache-2.0 许可证](LICENSE)。
