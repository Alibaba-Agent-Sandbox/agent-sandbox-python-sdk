# 访问阿里云 Agent Sandbox 极速版

## 配置 RAM 凭据

查询 Team、管理卷、快照和 API Key 等 POP 操作使用阿里云 RAM 身份。更新、重置或删除一个 Key 还需要 `sandbox:DescribeApiKey` 权限，以核对传入的 Team 和 Key ID。可以让官方凭据链读取运行环境的角色、STS 临时凭据或访问密钥，也可以通过 `AgentSandbox(credential=...)` 传入已有的 `alibabacloud_credentials.client.Client`。如果用环境变量传入凭据，请在导入 SDK 前设置。杭州的 POP 端点为 `sandbox.cn-hangzhou.aliyuncs.com`。[阿里云 Python 凭据配置](https://help.aliyun.com/zh/sdk/developer-reference/v2-manage-python-access-credentials)

## 配置 Team API Key

`Sandbox.create`、`list`、`get_info`、`update`、`pause`、`connect`、`kill` 和 `allocate_l4_endpoint` 使用所选 Team 的 API Key。已有 Key 时，把它的明文和对应的 Team ID 一起交给客户端。Team ID 可以从 `client.Team.list()` 的结果取得，Key 明文由 Team 管理员提供，或来自创建时保存的结果。

```python
import os
from agent_sandbox_sdk import AgentSandbox

team_id = os.environ["SANDBOX_TEAM_ID"]
client = AgentSandbox(
    endpoint="sandbox.cn-hangzhou.aliyuncs.com",
    api_key=os.environ["SANDBOX_API_KEY"],
    api_key_team_id=team_id,
)
```

服务按 Key 的实际归属鉴权。显式配置 Key 时，`sb.team_id` 保存调用者提供的值。用 RAM 查询已有 Key 时，SDK 会核对云端记录的 Team ID。

只配置 RAM 时，SDK 用 `sandbox:ListApiKeys` 和 `sandbox:DescribeApiKey` 在指定 Team 中查找已启用且未过期的 Key。只有一个候选且服务返回明文时，SDK 才能复用它。杭州服务曾允许从详情读取明文。若服务只返回掩码、存在多个候选或没有可用 Key，请显式提供要使用的凭据。

默认设置只查找已有 Key。需要让 SDK 为没有可用 Key 的 Team 签发凭据时，可设置 `create_api_key_if_missing=True`，调用者须有 `sandbox:CreateApiKey` 权限。签发的是独立的长期 Team 凭据。多个进程共用同一 Team 时，可以预先配置同一把 Key，避免分别签发。

同一个客户端会在内存中保留自己创建的 Key，并按原 Team 和 Key ID 核对状态、有效期和可检测到的轮换。Team 后续增加其他 Key 时，该客户端仍使用自己创建的那把。原 Key 被删除、停用、过期或检测到轮换时，须重新提供有效凭据。新进程或新客户端需按已有 Key 的方式取用。清理自己创建的 Key 时，先用 `client.ApiKey.update(key_id, team_id=team_id, status="inactive")` 停用，查询详情确认后再调用 `client.ApiKey.delete(key_id, team_id=team_id)`。杭州服务对直接删除活动 Key 返回过 HTTP 400 `InvalidApiKeyStatus`。[Key 的调用及返回示例](preview-methods.md#apikey)

模板管理使用 RAM 凭据。配置四层入站网络时，Team Key 需要 `sandbox.runtime.vpc.configure` 权限；分配端口时需要 `sandbox-endpoint:allocate` 权限。[四层端点](preview-methods.md#sandboxallocate_l4_endpoint)

## 连接实例

使用标准地域 POP 地址时，SDK 能推导同地域的 Sandbox 控制地址。使用自定义 POP 地址时，另通过 `sandbox_endpoint` 指定可信的 Sandbox 控制地址。杭州的服务地址为 `https://api.cn-hangzhou.e2b.fc.aliyuncs.com`。

`Sandbox.create` 和 `Sandbox.connect` 在可信地域入口取得实例域名、envd 版本和令牌后，自动绑定 `commands`、`files` 和 `pty`。这些数据操作使用实例的 envd 令牌。受保护的业务端口使用独立的流量令牌。

从已取得的 `sb.result` 手动绑定数据接口时，请提供该实例经核实的 envd 版本和可信的 `envd_url`。签名文件 URL 还需实例专属的 `envd_direct_url`。管理手动绑定的实例时，在 `client.Sandbox` 或 `client.AsyncSandbox` 上显式提供 `sandbox_id` 和 `team_id`。调用句柄的 `sb.connect()` 后，从该句柄重新获取 `commands`、`files` 和 `pty`，先前保存的子对象仍使用旧连接。[绑定已有连接](data.md#绑定已有连接)

更新实例的 `network` 会替换整组网络配置，请一并传入需要保留的出网列表和规则。杭州 `base` 实例曾在关闭互联网访问时对外部 HTTPS 请求超时，还原网络配置后，同一地址恢复可达。按域名或 IPv4 地址设置 HTTP 规则时，可传 `transform.headers`。[Sandbox 参数与返回](preview-methods.md#sandbox)

## 原生 POP 操作

以下任务直接使用阿里云 POP API。

| 任务 | 服务与操作 |
| --- | --- |
| 管理自定义域名和证书 | Sandbox 的 `CreateCustomDomain`、`GetCustomDomain`、`ListCustomDomains`、`UpdateCustomDomain` 和 `DeleteCustomDomain`。[Sandbox API](https://api.aliyun.com/product/Sandbox) |
| 查询指标 | [GetMetricData](https://api.aliyun.com/api/Sandbox/2026-08-20/GetMetricData) |
| 按时间统计资源用量 | [GetResourceUsage](https://api.aliyun.com/api/Sandbox/2026-08-20/GetResourceUsage) |
| 将已有 Team 移入资源组 | Sandbox 的 `ChangeResourceGroup`。JSON 请求体的三个必填字符串是 `resourceType`（填 `"Team"`）、`resourceId`（Team ID）和 `newResourceGroupId`（要移入的资源组 ID）。[ChangeResourceGroup](https://api.aliyun.com/api/Sandbox/2026-08-20/ChangeResourceGroup) |
| 管理资源组或独立管理资源标签 | [资源管理 API](https://api.aliyun.com/product/ResourceManager) · [标签 API](https://api.aliyun.com/product/Tag) |

SDK 也支持资源自身的相关字段。`Team.list(resource_group_id=...)` 按资源组筛选团队，`Snapshot.create(..., resource_tags=...)` 为新快照附上标签，`Quota.get_info(team_id=...)` 返回该 Team 的配额和服务提供的当前用量。
