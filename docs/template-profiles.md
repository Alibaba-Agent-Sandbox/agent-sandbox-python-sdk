# 创建多规格模板

同一个镜像可以准备多个 CPU 和内存组合。创建模板时指定默认规格。每次创建实例可以沿用默认值，也可以选另一档。命令、文件和终端的用法与普通实例相同。

## 配置共享存储

多规格模板需要共享云存储来保存各档的 ID 和操作进度。Python 和 Go 客户端使用同一份记录，换机器后也可以继续上次的操作。已有支持按版本进行原子条件写入的云存储时，可以实现 `agent_sandbox_sdk.TemplateProfileStore`，通过 `template_profile_store=` 传入。下面使用 SDK 随附的阿里云表格存储适配器。

在 Tablestore 中准备一张专用表。唯一主键为字符串 `scope`，数据生命周期选「永不过期」（TTL 为 `-1`）。同一账号、地域和 Team 的客户端使用同一张表。表级读取权限覆盖整张表，不同账号或需要隔离权限的 Team 请分表。每个 Team 的模板登记占一条记录，受单列字符串 2 MB 上限约束。SDK 不会自动创建实例或表。仅配置 Team Key 时，直接传入物理模板 ID 会按该 ID 启动。

从 SDK 源码目录安装表格存储依赖。

```bash
python -m pip install '.[tablestore]'
```

以下代码使用已配置的 RAM 凭据链。表格存储的地域访问地址、实例名和表名取自表格存储控制台。已有 Team API Key 时，将明文作为 `api_key`、对应 Team ID 作为 `api_key_team_id` 一起传给 `AgentSandbox`。也可使用 RAM 凭据读取该 Team 唯一有效的既有 Key。[凭据配置](configuration.md)

```python
import os
from alibabacloud_credentials.client import Client as RAMCredentials
from tablestore import OTSClient
from tablestore.credentials import Credentials, CredentialsProvider
from agent_sandbox_sdk import AgentSandbox
from agent_sandbox_sdk.tablestore_profiles import TemplateProfileStore

ram = RAMCredentials()

class TableCredentials(CredentialsProvider):
    def get_credentials(self):
        value = ram.get_credential()
        return Credentials(value.access_key_id, value.access_key_secret, value.security_token)

ots = OTSClient(
    os.environ["OTS_ENDPOINT"],
    instance_name=os.environ["OTS_INSTANCE"],
    credentials_provider=TableCredentials(),
)
client = AgentSandbox(
    endpoint="sandbox.cn-hangzhou.aliyuncs.com",
    credential=ram,
    template_profile_store=TemplateProfileStore(ots, os.environ["OTS_TABLE"]),
)
team_id = os.environ["SANDBOX_TEAM_ID"]
```

## 创建、选档和释放

```python
from uuid import uuid4
from agent_sandbox_sdk import UNSET

token = uuid4().hex
result = client.Template.create(
    name="reports", team_id=team_id, client_token=token,
    build_config={"image": os.environ["SANDBOX_TEMPLATE_IMAGE"]},
    runtime_config={"cpu": 1, "memory_size": 2048},
)
template_id = result.template.template_id
info = client.Template.get_info(template_id, team_id=team_id).template
for p in info.profiles:
    print(p.cpu, p.memory_size, p.template_id, p.status.state if p.status is not UNSET else None)
```

本例准备 1 核 2048 MB、2 核 4096 MB、4 核 8192 MB、8 核 16384 MB。第一档是默认值。创建时填写内置的任一组合只准备三档。仅填写 CPU 或内存、或者省略两者，会按现有方式创建一个单规格模板。Layer 保持单独管理。

要添加其他规格，在创建前设置 `AGENT_SANDBOX_TEMPLATE_PROFILES_FILE` 指向 UTF-8 JSON 文件。例如 `[{"cpu": 4, "memory_size": 12288}]`。相同组合只创建一次，续办已发起的操作无需这个文件。所有档的云模板名称都必须在 36 个字符以内。例如公开名 `reports` 的默认档为 `abx_reports_1_2048_d`，4 核档为 `abx_reports_4_8192`。各档都会占用模板配额并分别构建镜像。使用多规格模板时，构建配置不能填写镜像仓库明文密码。

所有档的 `status.state` 为 `ready` 后，可以启动实例。默认和指定规格两种调用都只创建一台。

```python
sb = client.Sandbox.create(team_id=team_id, template_id=template_id, cpu=4, memory_size=8192)
try:
    print(sb.result.sandbox.template_id)  # 默认档 ID
    print(sb.commands.run("echo ready").stdout, end="")
finally:
    sb.kill()
```

省略 `cpu` 和 `memory_size` 时，本例使用 1 核 2048 MB。只填一项时，必须只有一档匹配。比如额外准备了 4 核 12288 MB，只填 `cpu=4` 会抛出 `ValueError` 并列出两个组合。传两个值但没有匹配项也会抛出 `ValueError`。从快照创建不能指定规格。

| 要做的事 | 调用或结果 |
| --- | --- |
| 查询所有档 | `client.Template.get_info(template_id, team_id=team_id).template.profiles`。可传任一档的原始 ID |
| 列出模板 | `client.Template.list(team_id=team_id).next_items()`。建齐后只显示公开名称和默认 ID，每项占一个分页名额 |
| 查预热池对应的真实模板 ID | `client.Template.resolve_id(template_id, team_id=team_id, cpu=4, memory_size=8192)`。将该 ID 传给 `WarmPool`；缓存也按真实 ID 操作 |
| 修改所有档的共同配置 | `client.Template.update(template_id, team_id=team_id, build_config={"image": image})`。各档保留原 CPU 和内存 |
| 查看某个模板启动的实例 | `client.Sandbox.list(team_id=team_id, template_id=template_id).next_items()`。只能筛选已登记的多规格模板；来源不清楚时取页报错 |
| 重连原实例 | `client.Sandbox.connect(sandbox_id, team_id=team_id)`。使用实例 ID，实例的实际规格不变 |
| 删除所有档 | `client.Template.delete(template_id, team_id=team_id)`。默认档最后删除 |

## 部分成功或构建失败

多规格创建、更新和删除可能部分成功。调用抛出 `TemplateOperationIncomplete` 时，`exc.operation_id` 是操作 ID，`exc.client_token` 是创建 token，`exc.members` 保存各档 ID 和进度。

```python
op = client.Template.get_operation(team_id=team_id, client_token=token)
for member in op.members:
    print(member.cpu, member.memory_size, member.template_id, member.operation_state)
# 确认拒绝原因已经处理后：
result = op.resume()
```

| 看到的结果 | 含义和可用操作 |
| --- | --- |
| `pending`、`failed` | 尚未提交或已被服务明确拒绝。可用 `op.resume()` 继续；已成功的档会跳过。可从 `member.error.code` 和 `member.error.request_id` 查看服务返回的错误 |
| `in_flight`、`unknown` | 已开始发送，结果还未确定。SDK 不会重复提交。保留操作 ID、已知模板 ID 和请求 ID，查询原资源；结果不明确时请联系服务支持 |
| 操作 `done`，但 `status.state` 为 `building` 或 `error` | 该档已取得 ID。`building` 可按原 ID 继续查询；`error` 可从 `status.reason` 读取原因。所有档均存在后可用 `Template.update` 更正共同配置 |
| 只有部分档已删除 | 用任一原始成员 ID 查询 `Template.get_info`。再次删除或续办只处理未完成项。全部删除后，旧 ID 的详情返回 404 |
| 尚未取得所有模板 ID，决定放弃创建 | 用 `op.cancel()` 清理已确认创建的档。仍有结果未确定的写入时，取消会报错 |
| 创建实例已取得 ID，随后出现异常 | 异常上的 `sandbox_id` 可用于查询、连接和释放该实例。未返回 ID 时，不能确定是否已经创建 |

读取多规格模板详情或分页时，遇到限流、502、503、504 或连接中断最多尝试三次。两次重试分别等待 1 秒、2 秒；服务指定了更晚的 `Retry-After` 时按该值等待。等待将超出本次查询时限时，直接返回错误。

异步入口为 `client.AsyncTemplate` 和 `client.AsyncSandbox`。方法调用加 `await`，列表使用 `await pages.next_items()`。共享存储的访问失败时，按模板筛选实例会报错。已知实例 ID 的查询或重连仍可返回云端原有标识。

## 权限

运行模板管理的身份需要下列 Sandbox 权限。当前这些操作的 RAM 策略使用 `Resource: "*"`。Team ID 仍须与模板所属团队一致。表格存储权限可限定到这一张表。[Sandbox API 授权元数据](https://api.aliyun.com/meta/v1/products/Sandbox/versions/2026-08-20/api-docs.json) · [表格存储资源 ARN](https://www.alibabacloud.com/help/zh/tablestore/table-store-service/authorization-policy-syntax-and-elements) · [表格存储限制](https://www.alibabacloud.com/help/en/tablestore/table-store-service/product-overview/general-limits-of-tablestore/)

| 功能 | Sandbox 权限 | Tablestore 权限（仅指定表） |
| --- | --- | --- |
| 建立多规格模板 | `sandbox:ListTemplates`、`sandbox:CreateTemplate` | `ots:GetRow`、`ots:PutRow` |
| 列举模板、按共同标签筛选 | `sandbox:ListTemplates`；筛选多规格模板的标签还需 `sandbox:GetTemplate` | `ots:GetRow` |
| 查看各档、解析实际 ID | `sandbox:GetTemplate`。删除尚未确认且已读不到任何原始成员时，读取进度还需 `sandbox:ListTemplates` | `ots:GetRow` |
| 更新或删除各档 | `sandbox:GetTemplate` 和对应的 `sandbox:UpdateTemplate` 或 `sandbox:DeleteTemplate`。重复读取已完成删除的结果还需 `sandbox:ListTemplates` | `ots:GetRow`、`ots:PutRow` |
| 查询、继续或取消操作 | `sandbox:ListTemplates`。继续还需原操作所需权限；取消已创建的档还需 `sandbox:GetTemplate`、`sandbox:DeleteTemplate` | 查询需 `ots:GetRow`，继续和取消还需 `ots:PutRow` |
| 按多规格模板启动 | 所属 Team 的 API Key 和 `sandbox:GetTemplate`；按公开名称启动还需 `sandbox:ListTemplates` | `ots:GetRow`、`ots:PutRow` |
| 读取或重连一个实例 | 所属 Team 的 API Key。用 RAM 查找既有 Key 时，另需 `sandbox:ListApiKeys` 和 `sandbox:DescribeApiKey` | `ots:GetRow` |
| 列出实例、按模板筛选实例 | 同上 | `ots:GetRow`、`ots:BatchGetRow` |

以下策略仅用于**按模板 ID 启动多规格实例**，假设应用已配置 Team API Key。把占位符替换为创建表格存储实例的地域、账号 ID、实例名和表名。RAM 管理员在「权限管理 → 权限策略」中新建自定义策略，并将它授予实际运行应用的 RAM 用户或角色。其他任务按上表增加对应 Action。

```json
{
  "Version": "1",
  "Statement": [
    {"Effect": "Allow", "Action": ["sandbox:GetTemplate"], "Resource": "*"},
    {"Effect": "Allow", "Action": ["ots:GetRow", "ots:PutRow"],
     "Resource": "acs:ots:<region>:<account-id>:instance/<instance-name>/table/<table-name>"}
  ]
}
```
