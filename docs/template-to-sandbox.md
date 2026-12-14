# 从镜像创建模板并启动沙箱

用 Python 在沙箱里运行 Python，计算 10、20 和 12 的总和。已有就绪模板时，直接用[示例一](#用已有模板启动沙箱)。需要从自己的镜像创建模板时，使用[示例二](#从镜像创建临时模板并启动沙箱)。两段程序各自完整，都会释放创建的实例。运行会消耗云资源。

先[安装 SDK](../README.md#从源码安装)。第一个示例用异步调用，第二个用同步调用。

## 选择地域、Team 和凭据

在 [Agent Sandbox 控制台](https://console.aliyun.com/sandbox)选择极速版、地域和 Team，复制 **Team ID**。也可[用 SDK 查询 Team](team.md#查询云资源)。以下示例使用 Bash，环境变量由示例程序读取。换地域时请同时更换端点、Team 和模板。

```bash
export SANDBOX_ENDPOINT=sandbox.cn-hangzhou.aliyuncs.com
export SANDBOX_TEAM_ID='替换为目标 Team ID'
```

| 已有条件 | 配置方式 | 适用任务 |
| --- | --- | --- |
| 有该 Team 的 API Key | 在该 Team 的 API Key 管理页取得已有 Key 的明文，通过密钥管理工具注入 `SANDBOX_API_KEY`。掩码不能用于调用 | 用真实模板 ID 启动、执行、释放。示例一显式使用这把 Key，不会用 RAM 查询 Key |
| RAM 用户或角色有模板创建、读取、删除权限，并可读取已有 Key | 让 SDK 读取默认凭据链，保持 `SANDBOX_API_KEY` 未设置。Team 必须恰好有一把有效且可读取明文的 Key | 示范创建模板、查询构建、启动和清理的示例二 |
| 有模板管理权限，另有指定 Team Key | 同时配置 RAM 凭据和 `SANDBOX_API_KEY` | 示例二用 RAM 管模板，用指定的 Key 启动实例，无需读取其他 Key |

使用 RAM 时可通过运行平台绑定角色，或由安全配置注入 `ALIBABA_CLOUD_ACCESS_KEY_ID` 和 `ALIBABA_CLOUD_ACCESS_KEY_SECRET`。使用 STS 临时凭据时还需同一组的 `ALIBABA_CLOUD_SECURITY_TOKEN`。请勿把凭据写入代码、镜像或沙箱。两个程序都不会创建或重置 Key。[配置凭据与权限](configuration.md)

| 地址 | 在示例中如何填写 |
| --- | --- |
| POP 管理地址 | `endpoint` 填主机名，或用 `api_url` 填完整地址，如 `https://sandbox.cn-hangzhou.aliyuncs.com`。任选一个。示例一会在主机名前加 `https://` |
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
        api_url="https://" + os.environ["SANDBOX_ENDPOINT"],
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

程序只传镜像，不同时指定 CPU 和内存，因此只创建一个普通模板。拿到模板 ID 后，每 3 秒读取一次状态，最多等约 10 分钟。只有读到 `ready` 才启动实例。停止等待只表示程序已到期限。示例退出时会尝试先释放新实例，再删除新模板。要复用模板，请保留它的 ID，移除示例中的模板删除步骤，只在不再使用时删除。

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

## 出错或中断后如何处理

| 现象 | 建议操作 |
| --- | --- |
| 创建模板或读取 Key 报 403 | 先看失败的是哪个调用，再检查实际 RAM 身份、地域和上表对应的 Action。显式 Key 访问网关报 401 或 403 时，核对所属 Team、状态和访问限制 |
| 拿到模板 ID 后构建失败 | 用打印的模板名、ID 和请求 ID 定位构建，确认镜像地址、版本及拉取权限。构建排查期间如需保留模板，运行前先去掉删除步骤 |
| 已返回实例 ID，数据连接却失败 | 用打印的实例 ID [查详情或重连](sandbox.md)，无需再创建。用完后按该 ID 释放。若只拿到请求 ID，先核对控制台和该请求的结果 |
| 程序被中断或清理失败 | 在同一地域和 Team 按打印的 ID 检查并释放本次实例，再按 ID 核实并删除临时模板。保留已有模板、镜像和 Key |

查看[服务异常和请求 ID](preview-methods.md#读取请求-id-和公共响应信息)、[实例状态](sandbox.md#sandbox-状态)和[多规格选档](template.md#用同一个模板启动不同规格的实例)。
