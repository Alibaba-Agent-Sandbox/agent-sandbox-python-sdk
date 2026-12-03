# Agent Sandbox Python SDK

[English](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/main/README.en.md)

在 Python 应用中管理阿里云 Agent Sandbox 资源，用 `client.Sandbox` 或 `client.AsyncSandbox` 连接实例，通过 `commands` 运行命令、`files` 读写文件、`pty` 使用终端。

本分支 `main` 的产品版本为 **`0.0.1-preview`**，Python 包版本为 `0.0.1rc0`，适用于现行极速版服务。部署了新版 Template 和 Sandbox 控制 API 的端点可使用 [`0.0.1` 分支](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/tree/0.0.1)。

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

## 查询团队

下面的只读示例使用杭州地域的团队列表接口。运行 Python 前，请配置可执行 `sandbox:ListTeams` 的阿里云 RAM 身份，可使用 SDK 官方凭据链支持的角色或临时 STS 凭据。[阿里云 Python 凭据配置](https://help.aliyun.com/zh/sdk/developer-reference/v2-manage-python-access-credentials)

```python
from agent_sandbox_sdk import AgentSandbox

client = AgentSandbox(endpoint="sandbox.cn-hangzhou.aliyuncs.com")
teams = client.Team.list(page_size=10).next_items()
print(f"{len(teams)} team(s)")
for team in teams:
    print(team.team_name)
```

`next_items()` 读取第一页。示例打印本页团队数和名称。当前身份没有可见团队时，服务可能返回空页。

preview 创建或连接实例等 Sandbox 控制操作使用该 Team 的 API Key。已有 Key 时，向客户端传入 `api_key` 和 `api_key_team_id`。仅配置 RAM 凭据时，SDK 会在指定 Team 下查找唯一有效、可读取明文的既有 Key。实例内的命令和文件操作使用实例返回的 envd 令牌。[凭据设置与版本差异](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/main/docs/versions.md)

在 preview 中创建实例时，请传入该 Team 可用的现有模板 ID。五个 `Template` 云操作和 `Sandbox.allocate_l4_endpoint` 会在发出请求前抛出 `PreviewUnsupportedError`。`Template.list` 在读取第一页时报告这个限制。

管理自定义域名、资源组和资源标签，或查询指标与资源用量，请直接调用相应的阿里云 POP API。[原生 API 与旧版调用迁移](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/main/docs/versions.md#preview-中的原生-pop-操作)

## 文档与贡献

- [SDK 使用指南](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/main/docs/README.md)
- [Preview 方法、参数与实际返回](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/main/docs/preview-methods.md) · [可运行示例](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/main/examples/README.md)
- [命令、文件与终端](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/main/docs/data.md)
- [Sandbox 状态与 envd 健康检查](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/main/docs/sandbox-states.md)
- [提交问题](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/issues) · [贡献指南](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/main/CONTRIBUTING.md)

钉钉「Agent Sandbox 开发者工具交流群」群号为 `213605001586`。[加入开发者群](https://qr.dingtalk.com/action/joingroup?code=v1,k1,LSusypYdoGm4U0xoz1p1QSlgoBHeoi/kgpsl4uQ8qus=&_dt_no_comment=1&origin=1) · [入群二维码](https://api.agent.run/api/v1/uploads/up-x2G9-QN8rwuTx_0CKHcNkw.jpg)

## 许可证

本仓库尚未声明项目许可证。
