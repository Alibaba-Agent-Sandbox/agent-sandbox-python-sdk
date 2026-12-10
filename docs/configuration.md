# 访问阿里云 Agent Sandbox 极速版

## 配置 RAM 凭据

查询 Team 或管理模板、卷、快照和 API Key 时，使用有相应权限的 RAM 身份。例如，创建模板需要 `sandbox:CreateTemplate`，列出模板需要 `sandbox:ListTemplates`。SDK 可以读取已配置的角色、STS 临时凭据或访问密钥，也可以用 `AgentSandbox(credential=...)` 传入 `alibabacloud_credentials.client.Client`。通过环境变量配置时，请在导入 SDK 前设置。杭州地域的地址为 `sandbox.cn-hangzhou.aliyuncs.com`。[阿里云 Python 凭据配置](https://help.aliyun.com/zh/sdk/developer-reference/v2-manage-python-access-credentials)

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

`api_key_team_id` 填这把 Key 所属的 Team ID。通过显式 Key 创建实例时，`sb.team_id` 是你填写的值。

首次用 RAM 凭据查找 Key 时，需要 `sandbox:ListApiKeys` 和 `sandbox:DescribeApiKey` 权限。若 Team 里只有一把已启用、未过期且可读取完整值的 Key，SDK 会使用它。若没有可用 Key、存在多把有效 Key 或只能读取掩码，请直接配置要使用的 Key。

如果希望 Team 没有可用 Key 时自动创建，可设置 `create_api_key_if_missing=True`，并授予 `sandbox:CreateApiKey` 权限。创建的是长期 Key。多个进程共用一个 Team 时，可以预先配置同一把 Key，避免重复创建。

同一个客户端再次使用自己创建的 Key 时，按该 Key 的 ID 查询详情，只需要 `sandbox:DescribeApiKey` 权限。新客户端会重新查找。Key 失效、停用或已轮换时，请提供可用的 Key。

删除 Key 前，先用 `client.ApiKey.update(key_id, team_id=team_id, status="inactive")` 停用，再调用 `client.ApiKey.delete(key_id, team_id=team_id)`。直接删除活动 Key 会收到 `InvalidApiKeyStatus`。每次更新、重置或删除时，SDK 先调用一次 `DescribeApiKey` 核对 Key 所属的 Team，因此还需要 `sandbox:DescribeApiKey` 权限。核对成功后再发送一次写请求。[Key 的调用与返回](preview-methods.md#apikey)

配置私网 TCP 访问时，Team Key 需要 `sandbox.runtime.vpc.configure` 权限。给端口分配地址还需要 `sandbox-endpoint:allocate` 权限。[四层端点](preview-methods.md#sandboxallocate_l4_endpoint)

## 配置多规格模板

创建普通模板时同时填写 CPU 和内存，就能在启动实例时选规格。使用现有的 SDK 客户端和目标 Team 的模板权限即可。[多规格模板用法和 RAM 权限](template-profiles.md)

## 连接实例

使用标准地域地址时，只需设置 `endpoint`。使用自定义地址时，另用 `sandbox_endpoint` 指定该地域的 Sandbox 服务地址。杭州的 Sandbox 服务地址是 `https://api.cn-hangzhou.e2b.fc.aliyuncs.com`。

通过标准地域地址创建或连接实例后，可直接使用 `sb.commands`、`sb.files` 和 `sb.pty`。访问实例内受保护的 Web 服务时，把 `sb.traffic_access_token` 放到请求头 `e2b-traffic-access-token` 中。

对已有实例调用 `sb.connect()` 后，从 `sb` 重新获取 `commands`、`files` 或 `pty`。之前保存的子对象仍使用旧连接。若使用自定义入口，并已从服务提供方取得实例的确切地址和版本，可用已有的 `sb.result` 连接。[手动指定实例地址](data.md#手动指定实例地址)

更新实例的 `network` 会替换整组网络规则，请同时传入需要保留的配置。[Sandbox 参数与返回](preview-methods.md#sandbox)

## 使用出口 VPC

要让实例访问私网资源，在 `egress_vpc_config` 中填写同地域的 VPC、交换机和安全组 ID。

```python
sb = client.Sandbox.create(
    template_id=template_id, team_id=team_id,
    egress_vpc_config={"vpc_id": vpc_id, "v_switch_ids": [v_switch_id],
                       "security_group_id": security_group_id},
    network={"allow_public_traffic": False},
)
try:
    result = sb.commands.run("printf 'SDK-EGRESS-CMD\\n'", timeout=8, request_timeout=5)
    print(result.exit_code, repr(result.stdout))
finally:
    sb.kill()
```

**杭州实例实测输出**

```text
0 'SDK-EGRESS-CMD\n'
```

从 VPC 内连接沙箱的 TCP 服务时，另需在创建时指定 `ingress_vpc_config` 并申请端口。

## 原生 POP 操作

以下任务直接使用阿里云 POP API。

| 任务 | 服务与操作 |
| --- | --- |
| 管理自定义域名和证书 | Sandbox 的 `CreateCustomDomain`、`GetCustomDomain`、`ListCustomDomains`、`UpdateCustomDomain` 和 `DeleteCustomDomain`。[Sandbox API](https://api.aliyun.com/product/Sandbox) |
| 查询指标 | [GetMetricData](https://api.aliyun.com/api/Sandbox/2026-08-20/GetMetricData) |
| 按时间统计资源用量 | [GetResourceUsage](https://api.aliyun.com/api/Sandbox/2026-08-20/GetResourceUsage) |
| 将已有 Team 移入资源组 | 使用 Sandbox 的 `ChangeResourceGroup`，传入 `resourceType="Team"`、Team ID（`resourceId`）和目标资源组 ID（`newResourceGroupId`）。[ChangeResourceGroup](https://api.aliyun.com/api/Sandbox/2026-08-20/ChangeResourceGroup) |
| 管理资源组或独立管理资源标签 | [资源管理 API](https://api.aliyun.com/product/ResourceManager) · [标签 API](https://api.aliyun.com/product/Tag) |

SDK 也支持资源自身的相关字段。`Team.list(resource_group_id=...)` 按资源组筛选团队，`Snapshot.create(..., resource_tags=...)` 为新快照附上标签，`Quota.get_info(team_id=...)` 返回该 Team 的配额和服务提供的当前用量。
