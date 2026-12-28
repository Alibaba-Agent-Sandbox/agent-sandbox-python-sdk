# Agent Sandbox Python SDK

[English](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/v0.0.1-preview.1/README.en.md)

用 Python 从模板创建阿里云 Agent Sandbox 极速版实例，在沙箱中运行命令、读写文件或使用终端。SDK 提供同步入口 `client.Sandbox` 和异步入口 `client.AsyncSandbox`。

[快速开始](#从模板创建沙箱并运行-python) · [模板方法](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/v0.0.1-preview.1/docs/template.md) · [沙箱方法](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/v0.0.1-preview.1/docs/sandbox.md) · [全部使用指南](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/v0.0.1-preview.1/docs/README.md)

[配置 AK/SK、STS 或 API Key](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/v0.0.1-preview.1/docs/configuration.md) · [从镜像创建模板并启动沙箱](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/v0.0.1-preview.1/docs/template-to-sandbox.md)

## 从源码安装

SDK 需要 Python 3.10 或更高版本。下列命令使用 Git 和 Bash，在新的虚拟环境中安装固定标签 `v0.0.1-preview.1`。

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install "agent-sandbox-python-sdk @ git+https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk.git@v0.0.1-preview.1"
python -c "import agent_sandbox_sdk; print(agent_sandbox_sdk.__version__)"
```

`v0.0.1-preview.1` 是 Git 发布标签，Python 包版本按其版本格式显示为 `0.0.1rc1`。若当前环境已安装同包号的早期源码，先运行 `python -m pip uninstall agent-sandbox-python-sdk`，再执行安装命令。运行仓库内的完整示例前，按[示例指南](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/v0.0.1-preview.1/examples/README.md)获取本版源码。

本版提供 `Sandbox`、`Template`、`Snapshot`、`Volume`、`CustomDomain` 和 `ResourceUsage` 六个资源入口。按上面的命令安装后，请查看 [`v0.0.1-preview.1` 使用指南](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/v0.0.1-preview.1/docs/README.md)。

### 安装当前源码

在新的虚拟环境中安装 GitHub 当前源码。已检出仓库时，也可在仓库根目录运行 `python -m pip install .`。

```bash
python3 -m venv .venv-main
source .venv-main/bin/activate
python -m pip install "agent-sandbox-python-sdk @ git+https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk.git@main"
```

当前源码提供团队、API Key、配额、资源组和监控指标管理。[查看当前源码指南](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/main/docs/README.md#管理团队和云资源)

使用当前源码接入 [PrivateLink 私网](docs/configuration.md#通过-privatelink-从-vpc-访问实例)、[处理创建超时](docs/sandbox.md#创建超时或断连后查找实例)，或[配置销毁前的钩子](docs/template.md#配置销毁前的钩子)。

[配置当前源码的凭据](docs/configuration.md) · [运行完整示例](docs/template-to-sandbox.md)

## 从模板创建沙箱并运行 Python

首次使用，先按[凭据配置指南](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/v0.0.1-preview.1/docs/configuration.md)取得 Team ID、配置凭据并执行只读检查，再运行下方示例。用 `Template.create` 从镜像创建模板需要 RAM 凭据；用已有模板启动实例可以直接使用该 Team 的 API Key。

示例默认使用杭州，其他地域请设置对应的 POP 端点 `SANDBOX_ENDPOINT`。将该地域的 Team ID 设为 `SANDBOX_TEAM_ID`。示例默认使用 `base`。如要使用自己的模板，将该 Team 中已就绪且包含 Python 3 的 Linux 模板 ID 设为 `SANDBOX_TEMPLATE_ID`。[用 Python 创建模板](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/v0.0.1-preview.1/docs/template.md#templatecreate) · [控制台创建模板](https://help.aliyun.com/zh/agent-sandbox/console-management-custom-templates)

已有 Team API Key 时，将其设为 `SANDBOX_API_KEY`。也可以配置有权查询并读取该 Team 唯一有效 Key 的 RAM 身份。如已在应用中取得 AK/SK，可[构造凭据并传入 `credential=cred`](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/v0.0.1-preview.1/docs/configuration.md#配置-ram-凭据)，无需设置凭据环境变量。

将代码保存为 `hello_sandbox.py`，运行 `python hello_sandbox.py`。

```python
import os

from agent_sandbox_sdk import AgentSandbox

team_id = os.environ["SANDBOX_TEAM_ID"]
api_key = os.environ.get("SANDBOX_API_KEY") or None
client = AgentSandbox(
    endpoint=os.getenv("SANDBOX_ENDPOINT") or "sandbox.cn-hangzhou.aliyuncs.com",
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

[按任务查找全部指南](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/v0.0.1-preview.1/docs/README.md) · [运行完整示例](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/v0.0.1-preview.1/examples/README.md)

| 想做什么 | 使用指南 |
| --- | --- |
| 创建模板、查看构建状态、选择 CPU 和内存 | [模板](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/v0.0.1-preview.1/docs/template.md) · [多规格模板](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/v0.0.1-preview.1/docs/template.md#用同一个模板启动不同规格的实例) |
| 启动实例、重连、暂停、释放或从快照恢复 | [沙箱](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/v0.0.1-preview.1/docs/sandbox.md) · [实例状态](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/v0.0.1-preview.1/docs/sandbox.md#sandbox-状态) · [快照](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/v0.0.1-preview.1/docs/snapshot.md) |
| 在实例内运行程序、读写文件和使用版本控制 | [命令](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/v0.0.1-preview.1/docs/commands.md) · [文件](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/v0.0.1-preview.1/docs/files.md) · [交互终端](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/v0.0.1-preview.1/docs/pty.md) · [Git](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/v0.0.1-preview.1/docs/git.md) |
| 配置访问权限、调整请求选项或排查失败 | [凭据与 RAM 权限](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/v0.0.1-preview.1/docs/configuration.md) · [客户端选项](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/v0.0.1-preview.1/docs/client-options.md) · [查询请求 ID](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/v0.0.1-preview.1/docs/preview-methods.md#读取请求-id-和公共响应信息) |

[提交问题](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/issues) · [贡献指南](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/v0.0.1-preview.1/CONTRIBUTING.md)

钉钉「Agent Sandbox 开发者工具交流群」群号为 `213605001586`。[加入开发者群](https://qr.dingtalk.com/action/joingroup?code=v1,k1,LSusypYdoGm4U0xoz1p1QSlgoBHeoi/kgpsl4uQ8qus=&_dt_no_comment=1&origin=1) · [入群二维码](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/v0.0.1-preview.1/docs/assets/dingtalk-group.jpg)

## 许可证

本项目采用 [Apache License 2.0](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/v0.0.1-preview.1/LICENSE)。
