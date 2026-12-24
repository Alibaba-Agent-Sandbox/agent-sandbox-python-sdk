# Agent Sandbox Python SDK

[English](README.en.md)

用 Python 管理阿里云 Agent Sandbox 的模板、实例、快照和存储卷。主 SDK 默认只提供控制操作。需要读写文件、执行命令或使用终端时，安装并选择 E2B 插件。其他业务服务也可以提供[自己的插件](docs/client-options.md#为沙箱选择数据面插件)。

`0.0.1` 候选 SDK 面向阿里云 Sandbox `2026-12-15` 控制 API。若地域返回 `InvalidVersion`，请使用 `main` 分支的 preview。[Preview SDK](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/tree/main)

已使用 preview 的应用，先看[迁移清单](docs/versions.md)。实例创建和重连使用 RAM 凭据。实例内的命令和文件请求使用连接回执中的实例令牌。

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

本例需要 E2B 插件。仅使用 `sb.get_info()`、`sb.pause()` 或 `sb.kill()` 等管理方法时，直接用 `AgentSandbox(endpoint=endpoint)` 即可。

```bash
python -m pip install "git+https://github.com/Alibaba-Agent-Sandbox/data-plane-plugin.git@main#subdirectory=e2b/python/1.0.0"
```

准备一个运行 envd 且已安装 Python 3 的就绪二代 Linux 模板，并配置有权在该 Team 创建和删除实例的 RAM 身份。将地域服务端点、Team ID、模板 ID 分别设为 `SANDBOX_POP_ENDPOINT`、`SANDBOX_TEAM_ID`、`SANDBOX_TEMPLATE_ID`。如已在应用中取得 AK/SK，可[构造凭据并传入 `credential=cred`](docs/configuration.md#配置-ram-凭据)，无需设置凭据环境变量。

```python
import os

from agent_sandbox_e2b import E2BPlugin
from agent_sandbox_sdk import AgentSandbox

client = AgentSandbox(endpoint=os.environ["SANDBOX_POP_ENDPOINT"], data_plane=E2BPlugin())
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

命令输出 `Hello from the sandbox!`，`sb.kill()` 释放实例。此客户端已选择插件，使用标准地域端点时，用 `client.Sandbox.connect(...)` 连接已有实例后，也可直接运行命令或读写文件。[连接与数据操作](docs/data.md)

## 文档与贡献

- [从镜像创建模板并启动实例](docs/template-to-sandbox.md) · [模板](docs/template.md) · [沙箱](docs/sandbox.md) · [快照](docs/snapshot.md) · [存储卷](docs/volume.md)
- [团队](docs/team.md) · [API Key](docs/api-key.md) · [配额](docs/quota.md) · [自定义域名](docs/custom-domain.md) · [资源组](docs/resource-group.md)
- [监控指标](docs/metrics.md) · [资源用量](docs/resource-usage.md) · [客户端选项](docs/client-options.md) · [分页](docs/pagination.md) · [Git](docs/git.md)
- [控制方法、参数与返回值](docs/control.md)
- [按方法从 preview 迁移](docs/versions.md)
- [SDK 使用指南](docs/README.md) · [RAM 凭据与权限](docs/configuration.md)
- [命令、文件与终端](docs/data.md) · [选择数据面插件](docs/client-options.md#为沙箱选择数据面插件)
- [判断实例是否已终止或可以执行命令](docs/sandbox-states.md)
- [提交问题](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/issues) · [贡献指南](CONTRIBUTING.md)

钉钉「Agent Sandbox 开发者工具交流群」群号为 `213605001586`。[加入开发者群](https://qr.dingtalk.com/action/joingroup?code=v1,k1,LSusypYdoGm4U0xoz1p1QSlgoBHeoi/kgpsl4uQ8qus=&_dt_no_comment=1&origin=1) · [入群二维码](docs/assets/dingtalk-group.jpg)

## 许可证

本项目采用 [Apache-2.0 许可证](LICENSE)。
