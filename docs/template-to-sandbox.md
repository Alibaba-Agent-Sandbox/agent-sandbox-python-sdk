# 从镜像创建模板并启动沙箱

用 Python 在沙箱里运行 Python，计算 10、20 和 12 的总和。已有就绪模板时，直接用[示例一](#用已有模板启动沙箱)。需要从自己的镜像创建模板时，使用[示例二](#从镜像创建临时模板并启动沙箱)。两段程序各自完整，包含释放新实例的步骤。运行会消耗云资源。

Python 需要 3.10 或更新版本。已安装[当前源码](../README.md#安装当前源码)时，可直接跳到[凭据配置](#选择地域team-和凭据)。如果要使用发布标签，在独立虚拟环境运行以下 Bash 命令。

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install "git+https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk.git@v0.0.1-preview.1"
python -c "from importlib.metadata import version; print(version('agent-sandbox-python-sdk'))"
```

安装 Git 标签 `v0.0.1-preview.1` 后，Python 包版本显示为 `0.0.1rc1`。仅安装 SDK 即可把本页程序保存到任意工作目录运行，不依赖 CLI 或仓库内部模块。第一个示例用异步调用，第二个用同步调用。需要升级已有安装时，见[安装指南](../README.md#从源码安装)。

## 选择地域、Team 和凭据

在 [Agent Sandbox 控制台](https://console.aliyun.com/sandbox)选择极速版、地域和 Team，复制 **Team ID**。已安装[当前源码](../README.md#安装当前源码)时，也可[用 SDK 查询 Team](team.md#查询云资源)。以下示例使用 Bash，环境变量由示例程序读取。换地域时请同时更换端点、Team 和模板。

```bash
export SANDBOX_ENDPOINT=sandbox.cn-hangzhou.aliyuncs.com
export SANDBOX_TEAM_ID='替换为目标 Team ID'
```

| 已有条件 | 配置方式 | 适用任务 |
| --- | --- | --- |
| 有该 Team 的 API Key | 使用创建 Key 时保存的完整值，或由管理员安全分发已有 Key，通过密钥管理工具注入 `SANDBOX_API_KEY`。掩码不能用于调用 | 用真实模板 ID 启动、执行、释放。示例一显式使用这把 Key，不会用 RAM 查询 Key |
| RAM 用户或角色有模板创建、读取、删除权限，并可读取已有 Key | 让 SDK 读取默认凭据链，保持 `SANDBOX_API_KEY` 未设置。Team 必须恰好有一把有效且可读取明文的 Key | 示范创建模板、查询构建、启动和清理的示例二 |
| 有模板管理权限，另有指定 Team Key | 同时配置 RAM 凭据和 `SANDBOX_API_KEY` | 示例二用 RAM 管模板，用指定的 Key 启动实例，无需读取其他 Key |

使用 RAM 时可通过运行平台绑定角色，或在启动 Python 前注入 `ALIBABA_CLOUD_ACCESS_KEY_ID` 和 `ALIBABA_CLOUD_ACCESS_KEY_SECRET`。使用 STS 临时凭据时还需同一次签发的 `ALIBABA_CLOUD_SECURITY_TOKEN`。可复制的 AK/SK、STS 和 Team Key 配置步骤见[凭据指南](configuration.md#配置-ram-凭据)。`SANDBOX_*` 是下方程序读取的变量，不会从 `.env` 自动加载。两个程序都不会创建或重置 Key。

| 地址 | 在示例中如何填写 |
| --- | --- |
| POP 管理地址 | `endpoint` 填主机名，或用 `api_url` 填完整地址，如 `https://sandbox.cn-hangzhou.aliyuncs.com`。任选一个。两个示例均把 `SANDBOX_ENDPOINT` 传入 `endpoint` |
| 实例网关 | 标准地域自动选用同地域网关。杭州对应 `https://api.cn-hangzhou.e2b.fc.aliyuncs.com`。已配置可信自定义网关时才需指定 `sandbox_endpoint` |
| 实例内命令和文件 | 由创建或重连返回的实例路由和 envd 令牌访问。保留 `sandbox_url` 为空即可。业务端口的流量令牌另行使用 |

示例中的 `request_timeout` 为 20 秒，控制单次请求的等待时间。创建时的 `timeout` 为 120 秒，控制实例的运行期限。需要改代理、超时或单次调用地址时，请看[客户端选项](client-options.md)。

## 用已有模板启动沙箱

在所选 Team 的沙箱模板页复制一个状态为就绪、装有 Python 3 的 Linux 模板 ID。按上文设置 `SANDBOX_API_KEY`。程序使用真实 ID 启动实例，写入一个远端脚本并运行，结束时只释放新实例，保留原模板。

```bash
export SANDBOX_TEMPLATE_ID='替换为就绪模板的 ID'
```

将以下代码保存为 `existing.py`，运行 `python existing.py`。

```python
import asyncio
import os

from agent_sandbox_sdk import AgentSandbox, CloudResponseContractError


async def main():
    team = os.environ["SANDBOX_TEAM_ID"]
    client = AgentSandbox(
        endpoint=os.environ["SANDBOX_ENDPOINT"],
        api_key=os.environ["SANDBOX_API_KEY"],
        api_key_team_id=team,
        request_timeout=20,
    )
    try:
        sb = await client.AsyncSandbox.create(
            team_id=team, template_id=os.environ["SANDBOX_TEMPLATE_ID"],
            timeout=120, secure=True, network={"allow_public_traffic": False},
        )
    except CloudResponseContractError as exc:
        print("Check instance", getattr(exc, "sandbox_id", None), "request", exc.request_id)
        raise
    try:
        print("Sandbox", sb.sandbox_id, "request", sb.result.api_metadata.request_id)
        await sb.files.write("/tmp/total.py", "print(sum([10, 20, 12]))\n")
        result = await sb.commands.run("python3 /tmp/total.py")
        print(result.stdout, end="")
    finally:
        await sb.kill()


asyncio.run(main())
```

杭州实例实际输出，已替换标识符。

```text
Sandbox <sandbox-id> request <request-id>
42
```

## 从镜像创建临时模板并启动沙箱

准备一个该地域可拉取、含 Python 3、符合极速版要求的 Linux AMD64 镜像。填写镜像仓库提供的完整地址和版本。下面用的是平台可以直接拉取的镜像。私有仓库的登录信息、ACR 实例及网络配置见[模板构建参数](template.md#templatecreate)。没有镜像时，可[在控制台使用公共镜像创建模板](https://help.aliyun.com/zh/agent-sandbox/console-management-custom-templates)，然后按示例一运行。

### 授予程序使用的 RAM 身份所需权限

| 本例的操作 | RAM Action | 资源范围 |
| --- | --- | --- |
| 创建一个普通模板 | `sandbox:CreateTemplate` | `*` |
| 轮询该模板的构建状态 | `sandbox:GetTemplate` | `*` |
| 按真实 ID 删除本例新建的模板 | `sandbox:GetTemplate`、`sandbox:DeleteTemplate` | `*` |
| 未显式提供 Team Key 时查找、读取已有 Key | `sandbox:ListApiKeys`、`sandbox:DescribeApiKey` | `*` |

请管理员在 RAM 控制台的权限策略页面创建自定义策略，选用脚本编辑并粘贴下方 JSON。若已提供指定的 Team Key，删除第二条 Statement，保留前三个模板操作。表中的资源范围来自[服务授权定义](https://api.aliyun.com/product/Sandbox)。查询列表获取 Team ID 或使用多规格模板时，还需[相应的读取权限](configuration.md)。

```json
{
  "Version": "1",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": ["sandbox:CreateTemplate", "sandbox:GetTemplate", "sandbox:DeleteTemplate"],
      "Resource": "*"
    },
    {
      "Effect": "Allow",
      "Action": ["sandbox:ListApiKeys", "sandbox:DescribeApiKey"],
      "Resource": "*"
    }
  ]
}
```

在身份管理中选择程序实际使用的 RAM 用户或[角色](https://help.aliyun.com/zh/ram/user-guide/grant-permissions-to-a-ram-role)，单击“新增授权”，选中上述自定义策略并确认。STS 场景要授权给签发该会话的角色。使用显式 Key 时，确认它属于同一个 Team 且允许实例操作。

### 运行完整程序

在源码仓库根目录运行[示例文件](../examples/template_to_sandbox.py)。仅安装了 SDK 时，把下方完整程序保存为 `demo.py`，运行 `python demo.py`。

```bash
export SANDBOX_TEMPLATE_IMAGE='替换为可拉取的镜像地址和版本'
python examples/template_to_sandbox.py
```

程序只传镜像，不同时指定 CPU 和内存，因此只创建一个普通模板。创建响应返回模板 ID，表示创建请求已受理，**不表示构建已经成功**。拿到 ID 后，程序每 3 秒读取一次状态，最多等约 10 分钟，只有读到 `ready` 才启动实例。`error` 或 `updateFailed` 表示服务报告构建失败；本地等待到期只表示程序停止等待。

示例退出时会尝试先释放新实例，再删除新模板。Python 的 `finally` 清理调用也可能抛错，此时应保留终端中已经打印的实例和模板 ID，按本文末尾的清理步骤处理；不要只根据程序退出判断资源已释放。要复用模板，请保存 ID 并移除示例中的模板删除步骤，只在不再使用时删除。

```python
"""Build one temporary template, wait for readiness and run a private sandbox."""
import os
import time
from uuid import uuid4

from agent_sandbox_sdk import AgentSandbox, CloudResponseContractError, UNSET


def main():
    team = os.environ["SANDBOX_TEAM_ID"]
    image = os.environ["SANDBOX_TEMPLATE_IMAGE"]
    if not team or not image:
        raise ValueError("Set SANDBOX_TEAM_ID and SANDBOX_TEMPLATE_IMAGE")
    key = os.getenv("SANDBOX_API_KEY") or None
    client = AgentSandbox(
        endpoint=os.getenv("SANDBOX_ENDPOINT") or "sandbox.cn-hangzhou.aliyuncs.com",
        api_key=key, api_key_team_id=team if key else None, request_timeout=20,
    )
    name = "demo-" + uuid4().hex[:12]
    print("Creating", name, flush=True)
    created = client.Template.create(name=name, team_id=team, build_config={"image": image})
    template_id = created.template.template_id
    print("Template", template_id, "request", created.api_metadata.request_id, flush=True)
    try:
        deadline = time.monotonic() + 600
        while time.monotonic() < deadline:
            status = client.Template.get_info(template_id, team_id=team).template.status
            if status is not UNSET and status.state == "ready":
                break
            if status is not UNSET and status.state in ("error", "updateFailed"):
                raise RuntimeError(f"Template {template_id} build failed")
            time.sleep(3)
        else:
            raise TimeoutError(f"Stopped waiting for template {template_id}")

        try:
            sb = client.Sandbox.create(
                team_id=team, template_id=template_id, timeout=120,
                secure=True, network={"allow_public_traffic": False},
            )
        except CloudResponseContractError as exc:
            if sid := getattr(exc, "sandbox_id", None):
                print("Check instance", sid, "request", exc.request_id, flush=True)
            raise
        try:
            print("Sandbox", sb.sandbox_id, "request", sb.result.api_metadata.request_id, flush=True)
            result = sb.commands.run("python3 -c 'print(sum([10, 20, 12]))'")
            print(result.stdout, end="")
        finally:
            sb.kill()
    finally:
        client.Template.delete(template_id, team_id=team)


if __name__ == "__main__":
    main()
```

杭州实例实际输出，已替换随机名称和标识符。

```text
Creating <template-name>
Template <template-id> request <create-template-request-id>
Sandbox <sandbox-id> request <create-sandbox-request-id>
42
```

## 使用私有镜像

上面的完整程序假定服务可以拉取 `SANDBOX_TEMPLATE_IMAGE`。私有 OCI 仓库需要用户名和密码时，将程序中的 `build_config={"image": image}` 替换为以下配置，其余创建、等待、运行和清理流程不变：

```python
build_config={
    "image": image,
    "registry_config": {
        "auth_config": {
            "user_name": os.environ["SANDBOX_REGISTRY_USER"],
            "password": os.environ["SANDBOX_REGISTRY_PASSWORD"],
        },
    },
}
```

用户名和密码是镜像仓库的拉取凭据，和 RAM AK/SK、Team Key 都不同；由应用的密钥配置注入这两个示例变量。仓库需要 ACR 企业版实例标识或私网拉取时，还需按实际仓库配置 `acr_instance_id`、`registry_type` 和构建网络。不要仅凭客户端能拉镜像就推断云端构建器也能拉取；构建错误与原因从模板详情读取。[全部构建参数](template.md#templatecreate) · [官方镜像与模板创建说明](https://help.aliyun.com/zh/agent-sandbox/console-management-custom-templates)

## 选择 CPU 和内存并核对实例

需要让同一个模板支持不同规格时，在模板创建调用中同时填写默认 CPU 和内存，例如把示例二的创建语句改为：

```python
created = client.Template.create(
    name=name, team_id=team,
    build_config={"image": image},
    runtime_config={"cpu": 2, "memory_size": 4096},
)
template_id = created.template.template_id
for profile in created.template.profiles:
    print(profile.cpu, profile.memory_size, profile.template_id)
```

这会创建多规格模板，需要额外的 `sandbox:ListTemplates` 权限。未设置 `AGENT_SANDBOX_TEMPLATE_PROFILES` 时，以上默认档与内置清单去重后是 **2 核/4096 MB、4 核/8192 MB、8 核/16384 MB**，不含 1 核/2048 MB。每档都是云端资源，有各自的 ID 和构建状态。确认所需档的状态为 `ready` 后，再按默认模板 ID 和目标规格创建实例：

```python
sb = client.Sandbox.create(
    team_id=team, template_id=template_id,
    cpu=4, memory_size=8192, timeout=120,
    network={"allow_public_traffic": False},
)
try:
    info = client.Sandbox.get_info(sb.sandbox_id, team_id=team)
    print("Sandbox", info.sandbox_id, "CPU", info.cpu, "memory MB", info.memory_size)
    print("request", info.api_metadata.request_id)
    print(sb.commands.run("python3 -c 'print(42)'").stdout, end="")
finally:
    sb.kill()
```

这是替换示例二中实例创建与运行部分的代码，继续使用外层 `finally` 删除临时模板。`get_info` 是独立详情请求，打印的规格来自服务回包。不要用创建时传入的数值代替查询结果。

`cpu` 和 `memory_size` 必须同时填写或同时省略。选档会读取云模板的实际规格，需要 `sandbox:GetTemplate`，查找其他档还需 `sandbox:ListTemplates`。如果上述模板没有 1 核/2048 MB 档，传 `cpu=1, memory_size=2048` 会在查询模板后报无匹配规格，不会提交实例创建请求。要支持这一档，需在创建模板前设置自己的规格清单；它不会通过修改 `Sandbox.create` 自动产生。[完整多规格示例与 RAM 权限](template.md#用同一个模板启动不同规格的实例) · [可运行的创建、等待与选档程序](../examples/template_profiles.py)

## 出错或中断后如何处理

| 现象 | 建议操作 |
| --- | --- |
| 创建模板或读取 Key 报 403 | 先看失败的是哪个调用，再检查实际 RAM 身份、地域和上表对应的 Action。显式 Key 访问网关报 401 或 403 时，核对所属 Team、状态和访问限制 |
| 拿到模板 ID 后构建失败 | 用打印的模板名、ID 和请求 ID 定位构建，确认镜像地址、版本及拉取权限。构建排查期间如需保留模板，运行前先去掉删除步骤 |
| 已返回实例 ID，数据连接却失败 | 用打印的实例 ID [查详情或重连](sandbox.md)，无需再创建。用完后按该 ID 释放。若只拿到请求 ID，先核对控制台和该请求的结果 |
| 程序被中断或清理失败 | 在同一地域和 Team 按打印的 ID 检查并释放本次实例，再按 ID 核实并删除临时模板。保留已有模板、镜像和 Key |

查看[服务异常和请求 ID](preview-methods.md#读取请求-id-和公共响应信息)、[实例状态](sandbox.md#sandbox-状态)和[多规格选档](template.md#用同一个模板启动不同规格的实例)。

### 按 ID 清理本次资源

下面的脚本不会猜测资源归属。先确认填入的是本次示例打印的 ID，再设置 `SANDBOX_ID`；若还要删除本次新建模板，同时设置 `SANDBOX_TEMPLATE_ID`。已有模板不应随实例一起删除。

```python
import os
from agent_sandbox_sdk import AgentSandbox

team = os.environ["SANDBOX_TEAM_ID"]
key = os.getenv("SANDBOX_API_KEY") or None
client = AgentSandbox(
    endpoint=os.environ["SANDBOX_ENDPOINT"],
    api_key=key, api_key_team_id=team if key else None,
    request_timeout=20,
)
result = client.Sandbox.kill(os.environ["SANDBOX_ID"], team_id=team)
print("Kill", result.api_metadata.status_code, result.api_metadata.request_id)

# 仅在模板也由本次任务创建、且不再复用时执行：
# result = client.Template.delete(os.environ["SANDBOX_TEMPLATE_ID"], team_id=team)
# print("Delete template", result.api_metadata.status_code, result.api_metadata.request_id)
```

`kill` 使用所属 Team Key，模板删除需要 RAM 权限。多规格模板按任一成员 ID 删除时会删除关联的所有档位。删除实例后再查询详情通常返回 404；先核对错误对应的操作、错误码和资源 ID，网络错误或 403 不能说明资源已删除。遇到清理失败，保留服务错误及请求 ID，再用相同地域和 Team 核实。
