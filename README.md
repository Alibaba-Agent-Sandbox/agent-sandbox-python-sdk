# Agent Sandbox Python SDK

[English](README.en.md)

在 Python 应用中用已就绪的模板创建阿里云 Agent Sandbox 实例，运行命令、读写文件或使用终端。同步与异步入口分别是 `client.Sandbox` 和 `client.AsyncSandbox`。

`0.0.1` 候选 SDK 面向阿里云 Sandbox `2026-12-15` 控制 API。请先确认所选地域已提供该版本。2026-12-05，杭州端点对该版本的团队列表请求返回 HTTP 400 `InvalidVersion`。当前极速版服务可使用 `main` 分支的 preview。[Preview SDK](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/tree/main)

## 从候选源码安装

使用 Python 3.10 或更高版本。从候选源码根目录（含 `pyproject.toml`）在 Bash 中运行以下命令。最后一行将打印本地包版本 `0.0.1`。[候选源码](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/tree/feat/target-openapi-20261215) · [候选变更](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/pull/19)

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install .
python -c "import agent_sandbox_sdk; print(agent_sandbox_sdk.__version__)"
```

## 从模板创建 Sandbox 并运行命令

将 `SANDBOX_POP_ENDPOINT` 设为支持上述 API 的地域端点主机名，`SANDBOX_TEAM_ID` 设为所属 Team ID，`SANDBOX_TEMPLATE_ID` 设为该 Team 可用的就绪模板 ID。运行前，使用阿里云官方凭据链配置有权创建和删除该 Team 实例的 RAM 身份。[阿里云 Python 凭据配置](https://help.aliyun.com/zh/sdk/developer-reference/v2-manage-python-access-credentials)

程序打印新建实例 ID 后，根据这个 ID 从平台取得并输入该实例的实际 envd 版本、envd HTTPS 地址（协议和主机名，可含端口）。目标控制 API 的创建回执包含实例访问令牌，绑定数据接口时还需要这两个连接参数。示例将实例时限设为 600 秒。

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

绑定后，程序在实例内执行 `printf`，将命令标准输出写到本机终端。`finally` 释放本次创建的实例。目标服务在杭州尚无上述创建链路的成功回执。[实例连接和数据方法](docs/data.md)

46 个控制方法均使用 RAM 凭据。自定义域名、资源组、资源标签、指标和资源用量可通过阿里云原生 POP API 管理或查询。[按任务查看原生 POP 操作](docs/versions.md#自定义域名资源治理和监控)

## 文档与贡献

- [控制方法、参数与返回值](docs/control.md)
- [按方法从 preview 迁移](docs/versions.md)

- [SDK 使用指南](docs/README.md)
- [命令、文件与终端](docs/data.md)
- [Sandbox 状态与 envd 健康检查](docs/sandbox-states.md)
- [提交问题](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/issues) · [贡献指南](CONTRIBUTING.md)

钉钉「Agent Sandbox 开发者工具交流群」群号为 `213605001586`。[加入开发者群](https://qr.dingtalk.com/action/joingroup?code=v1,k1,LSusypYdoGm4U0xoz1p1QSlgoBHeoi/kgpsl4uQ8qus=&_dt_no_comment=1&origin=1) · [入群二维码](docs/assets/dingtalk-group.jpg)

## 许可证

本项目采用 [Apache-2.0 许可证](LICENSE)。
