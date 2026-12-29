# 创建、构建和管理模板

先按团队查询可用模板。已有就绪模板时，用它的 ID 启动实例。需要自己的运行环境时，可提交镜像或在代码中定义构建步骤，查询构建状态，等模板就绪后创建沙箱。[按 CPU 和内存选择规格](#用同一个模板启动不同规格的实例) · [用模板创建沙箱](sandbox.md)

[配置凭据](configuration.md) · [读取请求 ID](preview-methods.md#读取请求-id-和公共响应信息)

**查找和管理模板**　[`list`](#templatelist)、[`get_info`](#templateget_info)、[`create`](#templatecreate)、[`update`](#templateupdate)、[`delete`](#templatedelete)

**用 Team Key 查看物理模板和构建**　[`list_available`](#templatelist_available)、[`exists`](#templateexists)、[`alias_exists`](#templatealias_exists)、[`get_build_status`](#templateget_build_status)

**提交构建及标记版本**　[`build`](#templatebuild)、[`build_in_background`](#templatebuild_in_background)、[`get_tags`](#templateget_tags)、[`assign_tags`](#templateassign_tags)、[`remove_tags`](#templateremove_tags)

[选择基础镜像、编写构建步骤并设置就绪条件](#模板构建配方)

## 从镜像启动一个沙箱

1. 在 Team 中用自己的镜像[创建模板](#templatecreate)，保存返回的 `result.template.template_id`。如果已经有模板 ID，可直接查询它的状态。
2. 查询模板详情，确认 `result.template.status.state` 为 `"ready"` 后，使用同一个模板 ID 启动实例。[Template.get_info](#templateget_info) · [Sandbox.create](sandbox.md#sandboxcreate)
3. 用完实例后释放它。模板可以继续用于创建其他实例。需要一起清理时，再用模板 ID [删除模板](#templatedelete)。

使用 `Template.build` 或 `Template.build_in_background` 提交构建时，可以保存返回的模板 ID 和构建 ID，凭这两个 ID 逐次读取构建日志。[编写构建配置](#模板构建配方) · [查询构建状态](#templateget_build_status) · [打印构建日志](#打印模板构建日志)

## 配置销毁前的钩子

销毁前的钩子会在实例内运行指定命令，可用于保存数据或上报任务状态。[安装 SDK](../README.md#从源码安装)，再按[从镜像创建临时模板的示例](template-to-sandbox.md#从镜像创建临时模板并启动沙箱)设置地域、Team ID、镜像地址和凭据。在镜像中放入 `/opt/hooks/prestop.sh`，确保 `/bin/sh` 能读取执行。创建、查询和更新模板所需的 RAM Action 见[操作权限表](configuration.md#按方法授予权限)。启动和删除测试实例时使用该 Team 的 API Key。创建时请将 `worker-hook-test` 换成 Team 中未使用的模板名。

设置 `pre_stop` 时，必须填写 `exec.command`。数组首项是可执行文件，其余项是参数。创建模板时，空命令数组 `[]` 表示不配置钩子。`timeout_seconds` 以秒为单位，取正整数，省略或传 `None` 时服务默认 3 秒。

```python
import os

from agent_sandbox_sdk import AgentSandbox

team_id = os.environ["SANDBOX_TEAM_ID"]
image = os.environ["SANDBOX_TEMPLATE_IMAGE"]
client = AgentSandbox(
    endpoint=os.getenv("SANDBOX_ENDPOINT", "sandbox.cn-hangzhou.aliyuncs.com"),
    api_key=os.environ["SANDBOX_API_KEY"],
    api_key_team_id=team_id,
)
runtime_config = {
    "lifecycle_hook_config": {
        "pre_stop": {
            "exec": {"command": ["/bin/sh", "/opt/hooks/prestop.sh"]},
            "timeout_seconds": 5,
        },
    },
}

result = client.Template.create(
    "worker-hook-test",
    team_id=team_id,
    build_config={"image": image},
    runtime_config=runtime_config,
)
print(result.template.template_id, result.api_metadata.request_id)
```

给已有模板配置时，沿用上述 `runtime_config`。从模板列表或控制台取得该模板的 `template_id`，并确认其镜像包含脚本。

```python
result = client.Template.update(template_id, team_id=team_id, runtime_config=runtime_config)
print(result.template.template_id, result.api_metadata.request_id)
```

要核实钩子执行，可以让脚本在私有外部存储写入一条能识别本次测试的记录。给脚本提供仅能写入目标位置的临时权限，避免在镜像或钩子命令中写入长期凭据。

1. 模板回包不提供钩子配置。用 `result.template.template_id` [查询模板状态](#templateget_info)。等详情的 `template.status.state` 为 `"ready"` 后，用该 ID [创建一台测试实例](sandbox.md#sandboxcreate)。
2. 检查实例能访问目标存储，且本次测试记录尚不存在。保存 `sb.sandbox_id`，调用 [`sb.kill(request_timeout=30)`](sandbox.md#sandboxkill) 销毁实例。根据钩子的时限给删除请求留出等待时间。若删除请求超时，先用 [`client.Sandbox.get_info(sandbox_id, team_id=team_id)`](sandbox.md#sandboxget_info) 核对原实例的状态。
3. 从实例外核对记录内容，确认钩子实际执行。更新已有模板时，让新旧脚本写出可区分的记录。模板显示 `ready` 后，新实例仍可能执行旧钩子。若逐次核对发现仍是旧记录，创建新模板并验证钩子，再将创建请求切换到新模板 ID。测试结束后删除本次创建的测试模板和存储记录。

[创建钩子字段](https://help.aliyun.com/zh/agent-sandbox/api-sandbox-2026-08-20-createtemplatelifecyclehookconfig) · [更新钩子字段](https://help.aliyun.com/zh/agent-sandbox/api-sandbox-2026-08-20-publicupdatetemplatelifecyclehookconfig)

## Template

### `Template.list`

**调用**

```python
items = client.Template.list(team_id=team_id, max_results=2).next_items()
print([{"template_id": t.template_id, "name": t.name} for t in items])
```

**实际输出**

```text
[{'template_id': '<template-id-1>', 'name': '<template-name-1>'}, {'template_id': '<template-id-2>', 'name': '<template-name-2>'}]
```

如果某一档的规格或标签信息不足以确认它所属的多规格模板，列表会按该档在云端的原名和 ID 单独显示。用该 ID 调用 `Template.get_info` 也会返回这条物理模板记录。

要查看以 `e2` 开头的模板及其构建状态，可遍历分页器。下例中的模板名已脱敏。

```python
from agent_sandbox_sdk import UNSET

pages = client.Template.list(team_id=team_id, prefix="e2", max_results=1)
while pages.has_next:
    for template in pages.next_items():
        state = template.status.state if template.status is not UNSET else UNSET
        print(template.name, state, pages.last_metadata.status_code)
```

```text
<template-name> ready 200
```

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | 要查询普通模板和 Layer 的 Team ID。需要 `sandbox:ListTemplates` 权限 |
| `prefix` | `str` | 非必填 | 按创建模板时填写的名称前缀筛选，区分大小写。省略或传 `""` 时保留符合其他条件的全部模板。手动翻页时沿用相同的前缀、标签和每页条数 |
| `max_results` | `int` | 非必填 | 请求的每页物理模板数，省略时采用服务默认值。多规格模板按可见的默认档占一项，显示创建时的名称。合并后本页条数可能少于 `max_results`，也可能为空 |
| `next_token` | `str / None` | 非必填 | 上一页的续页标记。按前缀查询时，可用普通模板的原生游标。`tpl:ordinary:` 和 `tpl:managed:` 开头的标记用于区分查询阶段，完整遍历时请原样沿用 SDK 返回的标记 |
| `resource_tags` | `list[ListTemplatesResourceTagsItem]` | 非必填 | 标签筛选，例如 `[{"tag_key": "stage", "tag_value": "dev"}]`。多规格模板须各档均可见且都匹配。每项的 `tag_key`、`tag_value` 均非必填 |
| `request_timeout` | `float / None` | 非必填 | 本次请求的超时秒数 |
| `api_headers` | `dict[str, str] / None` | 非必填 | 附加请求头 |

例如 `max_results=10`，合并后连续三页可能分别有 10、5、8 个模板。当前页也可能为空。继续读取，直到 `pages.has_next` 为 `False`。

配置字典中带 `*` 的键在传入该字典时必填。

| 配置类型 | 字段与类型 |
| --- | --- |
| `ListTemplatesResourceTagsItem` | `tag_key: str`、`tag_value: str` |

**出参**　同步返回 `CloudPaginator[TemplateInfo, TemplatePage]`，异步返回 `AsyncCloudPaginator[TemplateInfo, TemplatePage]`。

<a id="preview-control-page-template"></a>

| 出参字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `pages.has_next` | `bool` | 初始为 `True` | 能继续取页时为 `True`。读完最后一页或发现分页格式错误时为 `False`。 |
| `pages.next_token` | `str` 或 `None` | 可能为 `None` | 初始为传入的游标，省略时为 `None`。成功取页后是下一页的游标，读完为 `None`。 |
| `pages.last_result` | `TemplatePage` 或 `UNSET` | 取得首个响应前为 `UNSET` | 最近收到的整页结果。 |
| `pages.last_metadata` | `ApiMetadata` 或 `UNSET` | 取得首个响应前为 `UNSET` | 最近一页的响应信息，即 `last_result.api_metadata`。 |
| `pages.pagination_error` | `PaginationContractError` 或 `None` | 初始为 `None` | 页中缺少条目列表或重复返回同一游标时保存的异常，`next_items()` 同时抛出该异常。 |
| `pages.pagination_error.message` | `str` | 发生分页错误时 | 错误说明。 |
| `pages.pagination_error.details` | `dict` | 发生分页错误时 | 空字典。 |
| `pages.pagination_error.last_result` | `TemplatePage` | 发生分页错误时 | 发生错误的那一页。 |
| `pages.pagination_error.request_id` | `str` | 可缺 | 发生分页错误的那一页的请求 ID |

调用 `pages.next_items()`（异步加 `await`）返回 `list[TemplateInfo]`，本页无匹配项时为 `[]`。`page = pages.last_result`。分页器不会为凑满 `max_results` 补读下一页。按用户标签筛选多规格模板时，SDK 会额外查询其他规格，确认每一档都匹配。按前缀查询时，分页器先查普通模板，再查匹配公开名称的多规格模板。只要 `pages.has_next` 为 `True` 就继续读取，包括当前页为空的情况。

| 出参字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `page.request_id` | `str` 或 `None` | 未返回时为 `None` | 请求 ID。正文省略时取响应头。 |
| `page.code` | `str` 或 `None` | 未返回时为 `None` | 业务结果码。 |
| `page.message` | `str` 或 `None` | 未返回时为 `None` | 业务结果说明。 |
| `page.templates` | `list[TemplateInfo]` | 必返 | 本页条目列表，可以为空。 |
| `page.next_token` | `str` | 可缺 | 下一页的游标。省略或空字符串表示已到末页。用 `pages.has_next` 判断是否继续。 |
| `page.max_results` | `int` | 可缺 | 服务返回的物理模板页上限，服务省略时为 `UNSET`。合并后的实际条数用 `len(page.templates)` 读取。 |
| `page.api_metadata` | `ApiMetadata` | 必返 | 本次请求的响应信息。 |
| `page.api_metadata.status_code` | `int` | 必返 | HTTP 响应状态码。 |
| `page.api_metadata.headers` | `dict[str, str]` | 必返 | 响应头，可为空。认证和令牌相关的头已过滤。 |
| `page.api_metadata.request_id` | `str` | 可缺 | 请求 ID。 |
| `page.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 空映射。 |
| `page.extra_fields` | `dict[str, Any]` | 必返 | 服务返回的其他字段，可为空字典。 |

`item` 为本页列表中的一个 `TemplateInfo`。

| 出参字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `item.template_id` | `str` | 必返 | 单规格模板的 ID，或多规格模板默认档的 ID。默认档是创建时填写的规格，不是最小规格。 |
| `item.name` | `str` | 可缺 | 模板名称。 |
| `item.team_id` | `str` | 必返 | 模板所属的 Team ID。 |
| `item.team_name` | `str` | 可缺 | 模板所属的 Team 名称。 |
| `item.resource_group_id` | `str` | 可缺 | 资源组 ID。 |
| `item.resource_tags` | `list[TemplateInfoResourceTagsItem]` | 可缺 | 资源标签。 |
| `item.resource_tags[i].tag_key` | `str` | 可缺 | 标签键。 |
| `item.resource_tags[i].tag_value` | `str` | 可缺 | 标签值。 |
| `item.runtime_config` | `PublicTemplateRuntimeConfigInfo` | 可缺 | 模板的资源与网络配置。服务省略时为 `UNSET`。 |
| `item.build_config` | `PublicTemplateBuildConfigInfo` | 可缺 | 镜像及构建配置。 |
| `item.created_time` | `str` | 可缺 | 创建时间。 |
| `item.status` | `PublicTemplateStatusInfo` | 可缺 | 构建状态和失败原因。 |
| `item.template_type` | `str` | 必返 | 普通模板为 `default`，Layer 为 `layer`。服务省略类型或返回空字符串时按 `default` 读取，其他非空字符串原样返回。 |
| `item.profiles` | `list[TemplateProfileInfo]` | 为 `UNSET` | 用 `Template.get_info` 查询所有规格。 |
| `item.runtime_config.cpu` | `int` 或 `float` | 可缺 | 模板配置的 vCPU 核数。 |
| `item.runtime_config.memory_size` | `int` | 可缺 | 内存容量，单位 MB。 |
| `item.runtime_config.disk_size` | `int` | 可缺 | 磁盘容量，单位 MB。 |
| `item.runtime_config.sandbox_config` | `TemplateGenerationConfigInfo` | 可缺 | 实例代际配置。服务省略时为 `UNSET`。 |
| `item.runtime_config.sandbox_config.generation` | `int` | 可缺 | 服务返回的实例代际 |
| `item.runtime_config.allow_internet_access` | `bool` | 可缺 | 默认是否允许实例访问互联网。服务省略时为 `UNSET`，明确关闭时为 `False`。 |
| `item.runtime_config.egress_vpc_config` | `PublicTemplateVPCConfigInfo` | 可缺 | 实例的出站 VPC 配置。 |
| `item.runtime_config.allowed_vpcs` | `list[str]` | 可缺 | 允许的入站来源 VPC ID。 |
| `item.runtime_config.log_config` | `PublicTemplateLogConfigInfo` | 可缺 | 日志投递位置。 |
| `item.runtime_config.egress_vpc_config.vpc_id` | `str` | 可缺 | 出站 VPC ID。 |
| `item.runtime_config.egress_vpc_config.security_group_id` | `str` | 可缺 | 安全组 ID。 |
| `item.runtime_config.egress_vpc_config.v_switch_ids` | `list[str]` | 可缺 | 交换机 ID 列表。 |
| `item.runtime_config.egress_vpc_config.role` | `str` | 可缺 | 用于配置出站网络的 RAM 角色。 |
| `item.runtime_config.log_config.project` | `str` | 可缺 | 日志服务 Project 名称。 |
| `item.runtime_config.log_config.logstore` | `str` | 可缺 | 日志服务 Logstore 名称。 |
| `item.build_config.image` | `str` | 可缺 | 源镜像地址。 |
| `item.build_config.network_config` | `PublicTemplateBuildNetworkConfigInfo` | 可缺 | 构建时使用的网络。 |
| `item.build_config.os_type` | `str` | 可缺 | 操作系统和架构。 |
| `item.build_config.acr_instance_id` | `str` | 可缺 | 服务返回的源 ACR 企业版实例 ID。 |
| `item.build_config.envd_inject` | `TemplateEnvdInjectConfigInfo` | 可缺 | 读取此模板的 envd 注入配置。 |
| `item.build_config.envd_inject.enabled` | `bool` | 可缺 | 是否启用 envd 注入 |
| `item.build_config.copy` | `TemplateImageCopyStatusInfo` | 可缺 | 读取镜像复制配置与目标镜像信息。 |
| `item.build_config.copy.enabled` | `bool` | 可缺 | 是否启用镜像复制 |
| `item.build_config.copy.image` | `str` | 可缺 | 目标镜像地址 |
| `item.build_config.copy.registry_type` | `str` | 可缺 | 目标仓库类型 |
| `item.build_config.copy.acr_instance_id` | `str` | 可缺 | 目标 ACR 企业版实例 ID |
| `item.build_config.start_command` | `str` | 可缺 | 启动命令。 |
| `item.build_config.ready_command` | `str` | 可缺 | 就绪检查命令。 |
| `item.build_config.steps` | `list[PublicTemplateStepInfo]` | 可缺 | 按执行顺序排列的构建步骤。 |
| `item.build_config.install_storage_clients` | `bool` | 可缺 | 是否安装存储客户端。 |
| `item.build_config.network_config.vpc_id` | `str` | 可缺 | 构建网络的 VPC ID。 |
| `item.build_config.network_config.v_switch_id` | `str` | 可缺 | 交换机 ID。 |
| `item.build_config.network_config.security_group_id` | `str` | 可缺 | 安全组 ID。 |
| `item.build_config.steps[i].type` | `str` | 可缺 | 构建指令类型，如 `RUN`、`ENV`、`USER`、`WORKDIR`。 |
| `item.build_config.steps[i].args` | `list[str]` | 可缺 | 按原顺序排列的指令参数。 |
| `item.status.state` | `str` | 可缺 | `building` 构建中，`ready` 已就绪，`updating` 更新中，`updateFailed` 更新失败，`error` 构建失败。 |
| `item.status.reason` | `PublicTemplateStatusReasonInfo` | 可缺 | 失败原因。 |
| `item.status.finished_at` | `str` | 可缺 | 构建或更新的完成时间。 |
| `item.status.reason.message` | `str` | 可缺 | 错误说明。 |
| `item.status.reason.step` | `str` | 可缺 | 出错的步骤。 |

本页的条目和嵌套对象也可读取 `api_metadata`（同一页的响应信息）和 `extra_fields`（附加字段）。

本次 HTTP 状态码和请求 ID 分别读取 `pages.last_metadata.status_code`、`pages.last_metadata.request_id`。先调用 `pages.next_items()` 读取该页。

### `Template.get_info`

`result.template.template_id` 是创建时指定的默认规格的真实 ID。`result.template.profiles[i].template_id` 和 `.status` 属于第 i 档。各档都为 `ready` 才表示全部构建就绪。

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `template_id` | `str` | 必填 | 普通模板或 Layer 模板的 ID。查询需要 `sandbox:GetTemplate`。两档及以上可传其中任一档的 ID，还需 `sandbox:ListTemplates`。已删除的 ID 返回 404 |
| `team_id` | `str` | 必填 | Team ID |
| `request_timeout` | `float / None` | 非必填 | 本次请求的超时秒数 |
| `api_headers` | `dict[str, str] / None` | 非必填 | 附加请求头 |

**出参**　`TemplateGetResult`。

<a id="preview-control-template"></a>
<a id="preview-control-template-config"></a>

| 出参字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.template` | `TemplateInfo` | 必返 | 模板信息。 |
| `result.code` | `str` 或 `None` | 未返回时为 `None` | 业务结果码。 |
| `result.message` | `str` 或 `None` | 未返回时为 `None` | 业务结果说明。 |
| `result.request_id` | `str` 或 `None` | 未返回时为 `None` | 请求 ID。正文省略时取响应头。 |
| `result.api_metadata` | `ApiMetadata` | 必返 | 本次请求的响应信息。 |
| `result.api_metadata.status_code` | `int` | 必返 | HTTP 响应状态码。 |
| `result.api_metadata.headers` | `dict[str, str]` | 必返 | 响应头，可为空。认证和令牌相关的头已过滤。 |
| `result.api_metadata.request_id` | `str` | 可缺 | 请求 ID。 |
| `result.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 空映射。 |
| `result.extra_fields` | `dict[str, Any]` | 必返 | 服务返回的其他字段，可为空字典。 |

| 出参字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.template.template_id` | `str` | 必返 | 单规格模板的 ID，或多规格模板默认档的 ID。默认档是创建时填写的 CPU 和内存对应的那一档，不是最小规格。 |
| `result.template.name` | `str` | 可缺 | 模板名称。 |
| `result.template.team_id` | `str` | 必返 | 模板所属的 Team ID。 |
| `result.template.team_name` | `str` | 可缺 | 模板所属的 Team 名称。 |
| `result.template.resource_group_id` | `str` | 可缺 | 资源组 ID。 |
| `result.template.resource_tags` | `list[TemplateInfoResourceTagsItem]` | 可缺 | 资源标签。 |
| `result.template.resource_tags[i].tag_key` | `str` | 可缺 | 标签键。 |
| `result.template.resource_tags[i].tag_value` | `str` | 可缺 | 标签值。 |
| `result.template.runtime_config` | `PublicTemplateRuntimeConfigInfo` | 可缺 | 模板的资源与网络配置。服务省略时为 `UNSET`。 |
| `result.template.build_config` | `PublicTemplateBuildConfigInfo` | 可缺 | 镜像及构建配置。 |
| `result.template.created_time` | `str` | 可缺 | 创建时间。 |
| `result.template.status` | `PublicTemplateStatusInfo` | 可缺 | 构建状态和失败原因。 |
| `result.template.template_type` | `str` | 必返 | 普通模板为 `default`，Layer 为 `layer`。服务省略类型或返回空字符串时按 `default` 读取，其他非空字符串原样返回。 |
| `result.template.profiles` | `list[TemplateProfileInfo]` | 多规格模板返回 | 第一项为创建时的默认档。创建时声明的某一档当前查不到时，本次查询抛出 `TemplateOperationError`，不返回不完整详情。 |
| `result.template.profiles[i].cloud_name` | `str` | 必返 | 这一档在控制台显示的名称。 |
| `result.template.profiles[i].cpu` | `int` 或 `float` | 必返 | vCPU 核数。 |
| `result.template.profiles[i].memory_size` | `int` | 必返 | 内存容量，单位 MB。 |
| `result.template.profiles[i].template_id` | `str` | 必返 | 该档自己的真实模板 ID。 |
| `result.template.profiles[i].status` | `PublicTemplateStatusInfo` | 可缺 | 这一档的构建状态。服务未返回状态时为 `UNSET`。构建状态为 `error` 时，查询仍成功返回该状态。 |
| `result.template.profiles[i].status.state` | `str` | 可缺 | `building`、`ready`、`error`、`updating` 或 `updateFailed`。 |
| `result.template.profiles[i].status.reason` | `PublicTemplateStatusReasonInfo` | 可缺 | 构建出错的步骤和说明。 |
| `result.template.profiles[i].status.reason.step` | `str` | 可缺 | 步骤。 |
| `result.template.profiles[i].status.reason.message` | `str` | 可缺 | 原因。 |
| `result.template.profiles[i].status.finished_at` | `str` | 可缺 | 构建结束时间。 |
| `result.template.runtime_config.cpu` | `int` 或 `float` | 可缺 | 模板配置的 vCPU 核数。 |
| `result.template.runtime_config.memory_size` | `int` | 可缺 | 内存容量，单位 MB。 |
| `result.template.runtime_config.disk_size` | `int` | 可缺 | 磁盘容量，单位 MB。 |
| `result.template.runtime_config.sandbox_config` | `TemplateGenerationConfigInfo` | 可缺 | 实例代际配置。服务省略时为 `UNSET`。 |
| `result.template.runtime_config.sandbox_config.generation` | `int` | 可缺 | 服务返回的实例代际 |
| `result.template.runtime_config.allow_internet_access` | `bool` | 可缺 | 默认是否允许实例访问互联网。服务省略时为 `UNSET`，明确关闭时为 `False`。 |
| `result.template.runtime_config.egress_vpc_config` | `PublicTemplateVPCConfigInfo` | 可缺 | 实例的出站 VPC 配置。 |
| `result.template.runtime_config.allowed_vpcs` | `list[str]` | 可缺 | 允许的入站来源 VPC ID。 |
| `result.template.runtime_config.log_config` | `PublicTemplateLogConfigInfo` | 可缺 | 日志投递位置。 |
| `result.template.runtime_config.egress_vpc_config.vpc_id` | `str` | 可缺 | 出站 VPC ID。 |
| `result.template.runtime_config.egress_vpc_config.security_group_id` | `str` | 可缺 | 安全组 ID。 |
| `result.template.runtime_config.egress_vpc_config.v_switch_ids` | `list[str]` | 可缺 | 交换机 ID 列表。 |
| `result.template.runtime_config.egress_vpc_config.role` | `str` | 可缺 | 用于配置出站网络的 RAM 角色。 |
| `result.template.runtime_config.log_config.project` | `str` | 可缺 | 日志服务 Project 名称。 |
| `result.template.runtime_config.log_config.logstore` | `str` | 可缺 | 日志服务 Logstore 名称。 |
| `result.template.build_config.image` | `str` | 可缺 | 源镜像地址。 |
| `result.template.build_config.network_config` | `PublicTemplateBuildNetworkConfigInfo` | 可缺 | 构建时使用的网络。 |
| `result.template.build_config.os_type` | `str` | 可缺 | 操作系统和架构。 |
| `result.template.build_config.acr_instance_id` | `str` | 可缺 | 服务返回的源 ACR 企业版实例 ID。 |
| `result.template.build_config.envd_inject` | `TemplateEnvdInjectConfigInfo` | 可缺 | 读取此模板的 envd 注入配置。 |
| `result.template.build_config.envd_inject.enabled` | `bool` | 可缺 | 是否启用 envd 注入 |
| `result.template.build_config.copy` | `TemplateImageCopyStatusInfo` | 可缺 | 读取镜像复制配置与目标镜像信息。 |
| `result.template.build_config.copy.enabled` | `bool` | 可缺 | 是否启用镜像复制 |
| `result.template.build_config.copy.image` | `str` | 可缺 | 目标镜像地址 |
| `result.template.build_config.copy.registry_type` | `str` | 可缺 | 目标仓库类型 |
| `result.template.build_config.copy.acr_instance_id` | `str` | 可缺 | 目标 ACR 企业版实例 ID |
| `result.template.build_config.start_command` | `str` | 可缺 | 启动命令。 |
| `result.template.build_config.ready_command` | `str` | 可缺 | 就绪检查命令。 |
| `result.template.build_config.steps` | `list[PublicTemplateStepInfo]` | 可缺 | 按执行顺序排列的构建步骤。 |
| `result.template.build_config.install_storage_clients` | `bool` | 可缺 | 是否安装存储客户端。 |
| `result.template.build_config.network_config.vpc_id` | `str` | 可缺 | 构建网络的 VPC ID。 |
| `result.template.build_config.network_config.v_switch_id` | `str` | 可缺 | 交换机 ID。 |
| `result.template.build_config.network_config.security_group_id` | `str` | 可缺 | 安全组 ID。 |
| `result.template.build_config.steps[i].type` | `str` | 可缺 | 构建指令类型，如 `RUN`、`ENV`、`USER`、`WORKDIR`。 |
| `result.template.build_config.steps[i].args` | `list[str]` | 可缺 | 按原顺序排列的指令参数。 |
| `result.template.status.state` | `str` | 可缺 | `building` 构建中，`ready` 已就绪，`updating` 更新中，`updateFailed` 更新失败，`error` 构建失败。 |
| `result.template.status.reason` | `PublicTemplateStatusReasonInfo` | 可缺 | 失败原因。 |
| `result.template.status.finished_at` | `str` | 可缺 | 构建或更新的完成时间。 |
| `result.template.status.reason.message` | `str` | 可缺 | 错误说明。 |
| `result.template.status.reason.step` | `str` | 可缺 | 出错的步骤。 |

模板对象 `result.template` 可读取 `api_metadata`（响应信息）和 `extra_fields`（附加字段）。

**调用**

```python
from agent_sandbox_sdk import UNSET

result = client.Template.get_info(template_id, team_id=team_id)
item = result.template
state = item.status.state if item.status is not UNSET else UNSET
memory = item.runtime_config.memory_size if item.runtime_config is not UNSET else UNSET
print(type(result).__name__, {"template_id": item.template_id, "state": state, "memory_size": memory})
```

**实际输出**

```text
TemplateGetResult {'template_id': '<template-id>', 'state': 'ready', 'memory_size': 2048}
```

### `Template.create`

**入参**

创建普通模板时，如果指定了 `team_id` 和非空名称，且 CPU 核数和内存容量（MB）都是清单能精确表示的正整数，SDK 会按[规格清单](#用同一个模板启动不同规格的实例)创建模板。你填写的规格是默认档，每档占一个云模板配额。

例如，`runtime_config={"cpu": 0.5, "memory_size": 2048}` 只提交一次创建请求，服务决定是否接受这组规格。省略 Team 或任一规格字段，设置零值、负数或无法按档位格式精确表示的规格，或创建 Layer 时，SDK 也只提交一次，并保留已填的规格值。

创建时若提供 `copy` 或 `envd_inject`，服务文档要求同时填写该动作的 `enabled`。SDK 保留省略状态，是否接受由服务决定。

创建成功表示已取得模板 ID。要确认构建结果，请读取 `Template.get_info` 的 `result.template.status.state` 和 `result.template.status.reason.message`（如有）。例如，杭州一次使用 0.5 核、2048 MB 的请求返回了模板 ID，随后构建状态为 `error`，原因是该运行时要求整数核。

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `name` | `str` | 必填 | Team 内唯一的模板名。多规格模板需填写非空名称，服务按各档完整名称校验 |
| `team_id` | `str` | 非必填 | 单次创建普通模板或 Layer 时可省略，由服务选择账号的默认 Team。创建多规格模板需指定 Team。创建需要 `sandbox:CreateTemplate`，多规格还需 `sandbox:ListTemplates`，清理已建档需 `sandbox:DeleteTemplate` |
| `runtime_config` | `TemplateRuntimeConfig / None` | 非必填 | 实例规格、网络、日志和生命周期钩子配置。创建 Layer 时传 `None` 与省略运行配置等价，仍会提交指定的源镜像等设置。也可提交代际、VPC 绑定等字段 |
| `runtime_config["cpu"]` | `int` 或 `float` | 非必填 | vCPU 核数，可含小数。服务决定可用规格 |
| `runtime_config["memory_size"]` | `int` | 非必填 | 内存容量（MB），例如 `8192` |
| `runtime_config["sandbox_config"]["generation"]` | `int` | 非必填 | 实例代际，1 表示一代，2 表示二代。普通模板省略时 SDK 使用第二代。Layer 省略时不发送代际。 |
| `runtime_config["lifecycle_hook_config"]` | `TemplateLifecycleHookConfigOptions` | 非必填 | 通过 `pre_stop` 配置 Sandbox 销毁前的钩子。见[配置示例](#配置销毁前的钩子) |
| `runtime_config["lifecycle_hook_config"]["pre_stop"]["exec"]["command"]` | `list[str]` | 非必填 | 设置 `pre_stop` 时必填。首项为可执行文件，其余项为参数。创建时传 `[]` 表示不设置钩子 |
| `runtime_config["lifecycle_hook_config"]["pre_stop"]["timeout_seconds"]` | `int / None` | 非必填 | 钩子的执行超时，单位秒，服务要求正整数。省略或传 `None` 时，服务文档给出的默认值为 3 秒。钩子执行会占用同步删除时间。 |
| `build_config` | `TemplateBuildConfig / LayerTemplateBuildConfig / FinalTemplateRecipe` | 非必填 | 普通模板与 Layer 均可提交构建字典或[通过代码生成的构建配置](#模板构建配方)。可单独传源镜像设置、构建动作，或显式传空字典。 |
| `build_config["registry_type"]` | `str` | 非必填 | 源镜像仓库类型，可取 `oci`、`acr`、`acree`。 |
| `build_config["acr_instance_id"]` | `str` | 非必填 | 源 ACR 企业版实例 ID。创建时源类型为 `acree` 必填。SDK 原样提交显式传入的字符串，由服务校验实例 ID。 |
| `build_config["copy"]` | `TemplateImageCopyConfig` | 非必填 | 镜像复制目标。目标镜像、仓库凭据、TLS 和网络均独立于源仓库。 |
| `build_config["copy"]["enabled"]` | `bool` | 非必填 | 是否启用镜像复制。传 `False` 明确关闭，省略时由服务判断 |
| `build_config["envd_inject"]["enabled"]` | `bool` | 非必填 | 是否请求注入 envd。传 `False` 明确关闭，省略时由服务判断 |
| `resource_tags` | `list[CreateTemplateResourceTagsItem]` | 非必填 | 自定义资源标签。多规格模板保留 `abx-profile-set`、`abx-profile-sizes` 两个标签键 |
| `template_type` | `str` | 非必填 | 省略或传 `"default"` 创建普通模板。传 `"layer"` 创建 Layer 模板，账号未开通 Layer 时返回 403。其他字符串原样提交，由服务判断是否支持。仅普通模板启用多规格和默认代际 |
| `request_timeout` | `float / None` | 非必填 | 本次请求的超时秒数 |
| `api_headers` | `dict[str, str] / None` | 非必填 | 附加请求头 |

| 配置类型 | 字段与类型 |
| --- | --- |
| `TemplateRuntimeConfig` | `cpu: int / float`、`memory_size: int`（MB）、`disk_size: int`（MB）、`allow_internet_access: bool`、`egress_vpc_config: CreateTemplateVPCConfigOptions`、`allowed_vpcs: list[str] / None`、`sandbox_config: TemplateGenerationConfigOptions`、`log_config: CreateTemplateLogConfigOptions`、`lifecycle_hook_config: TemplateLifecycleHookConfigOptions` |
| `TemplateLifecycleHookConfigOptions` | `pre_stop: TemplateLifecycleHookConfigOptionsPreStop` |
| `TemplateLifecycleHookConfigOptionsPreStop` | `exec: TemplateLifecycleHookConfigOptionsPreStopExec`、`timeout_seconds: int / None` |
| `TemplateLifecycleHookConfigOptionsPreStopExec` | `command: list[str]` |
| `TemplateGenerationConfigOptions` | `generation: int` |
| `TemplateEnvdInjectCreateConfigOptions` | `enabled: bool` |
| `CreateTemplateVPCConfigOptions` | `vpc_id: str`、`security_group_id: str`、`v_switch_ids: list[str]`、`role: str` |
| `CreateTemplateLogConfigOptions` | `project: str`、`logstore: str` |
| `TemplateBuildConfig` | `image: str`、`vpc_config: CreateTemplateBuildNetworkConfigOptions`、`registry_config: CreateTemplateRegistryConfigOptions`、`os_type: str`、`start_command: str`、`ready_command: str`、`steps: list[TemplateBuildStepOptions]`、`install_storage_clients: bool`、`registry_type: str`、`acr_instance_id: str`、`envd_inject: TemplateEnvdInjectCreateConfigOptions`、`copy: TemplateImageCopyConfig` |
| `CreateTemplateBuildNetworkConfigOptions` | `vpc_id: str`、`v_switch_id: str`、`security_group_id: str` |
| `CreateTemplateRegistryConfigOptions` | `auth_config: CreateTemplateRegistryAuthConfigOptions`、`cert_config: CreateTemplateRegistryCertConfigOptions` |
| `CreateTemplateRegistryAuthConfigOptions` | `user_name: str`、`password: str` |
| `CreateTemplateRegistryCertConfigOptions` | `insecure: bool` |
| `TemplateBuildStepOptions` | `type: str`、`args: list[str]`。常见指令有 `USER`、`WORKDIR`、`ENV` 和 `RUN`。省略 `type` 时不发送该字段，`{"type": ""}` 传空字符串。指令是否支持由服务判断。 |
| `TemplateImageCopyConfig` | `enabled: bool`（关闭复制传 `False`）、`image: str`（目标地址，省略时由服务派生标签）、`registry_type: str`（`oci`、`acr`、`acree`）、`acr_instance_id: str`（目标 ACR 企业版实例 ID）、`registry_config: TemplateCopyRegistryConfig` |
| `TemplateCopyRegistryConfig` | `auth_config: CreateTemplateRegistryAuthConfigOptions`（目标仓库用户名和密码）、`cert_config: CreateTemplateRegistryCertConfigOptions`（TLS）、`network_config: CreateTemplateBuildNetworkConfigOptions`（目标 VPC、交换机和安全组） |
| `LayerTemplateBuildConfig` | `image: str`、`vpc_config: LayerTemplateBuildConfigVpcConfig`、`registry_config: LayerTemplateBuildConfigRegistryConfig`、`os_type: str`、`start_command: str`、`ready_command: str`、`steps: list[TemplateBuildStepOptions]`、`install_storage_clients: bool`、`registry_type: str`、`acr_instance_id: str`、`envd_inject: TemplateEnvdInjectCreateConfigOptions`、`copy: TemplateImageCopyConfig` |
| `LayerTemplateBuildConfigRegistryConfig` | `auth_config: LayerTemplateBuildConfigRegistryConfigAuthConfig`、`cert_config: CreateTemplateRegistryCertConfigOptions` |
| `LayerTemplateBuildConfigRegistryConfigAuthConfig` | `user_name: str`、`password: str` |
| `LayerTemplateBuildConfigVpcConfig` | `vpc_id: str`、`v_switch_id: str`、`security_group_id: str` |
| `CreateTemplateResourceTagsItem` | `tag_key: str`、`tag_value: str` |


省略构建配置或仅提供源镜像时，服务根据源镜像决定构建流程。传入 `build_config={}` 会向服务提交一个空的构建动作对象。`copy`、`envd_inject` 和 `install_storage_clients` 可单独或一起提交，显式的 `False` 会保留。步骤按原顺序发送。省略的字段不会发送，空参数数组保留。架构、运行时代际、镜像、命令及步骤是否能成功构建由服务判定。提交后可用 `Template.get_info` 查构建状态和错误原因。

**出参**　`TemplateCreateResult`。

| 出参字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.template` | `TemplateInfo` | 必返 | 模板信息。 |
| `result.code` | `str` 或 `None` | 未返回时为 `None` | 业务结果码。 |
| `result.message` | `str` 或 `None` | 未返回时为 `None` | 业务结果说明。 |
| `result.request_id` | `str` 或 `None` | 未返回时为 `None` | 请求 ID。正文省略时取响应头。 |
| `result.api_metadata` | `ApiMetadata` | 必返 | 本次请求的响应信息。 |
| `result.api_metadata.status_code` | `int` | 必返 | HTTP 响应状态码。 |
| `result.api_metadata.headers` | `dict[str, str]` | 必返 | 响应头，可为空。认证和令牌相关的头已过滤。 |
| `result.api_metadata.request_id` | `str` | 可缺 | 请求 ID。 |
| `result.api_metadata.template_writes` | `tuple[TemplateWriteReceipt, ...]` | 多规格写入有回执时 | 每条包含 `action`、已取得的 `template_id`、服务返回的 `request_id` 和 `status_code`。部分失败从 `TemplateOperationError.template_writes` 读取 |
| `result.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 空映射。 |
| `result.extra_fields` | `dict[str, Any]` | 必返 | 服务返回的其他字段，可为空字典。 |

| 出参字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.template.template_id` | `str` | 必返 | 单规格模板的 ID，或多规格模板默认档的 ID。默认档是创建时填写的 CPU 和内存对应的那一档，不是最小规格。 |
| `result.template.name` | `str` | 多规格模板返回 | 创建时填写的公开名称。 |
| `result.template.team_id` | `str` | 始终为 `UNSET` | 模板所属的 Team ID。 |
| `result.template.team_name` | `str` | 始终为 `UNSET` | 模板所属的 Team 名称。 |
| `result.template.resource_group_id` | `str` | 始终为 `UNSET` | 资源组 ID。 |
| `result.template.resource_tags` | `list[TemplateInfoResourceTagsItem]` | 始终为 `UNSET` | 资源标签。 |
| `result.template.runtime_config` | `PublicTemplateRuntimeConfigInfo` | 始终为 `UNSET` | 模板的资源与网络配置。 |
| `result.template.build_config` | `PublicTemplateBuildConfigInfo` | 始终为 `UNSET` | 镜像及构建配置。 |
| `result.template.created_time` | `str` | 始终为 `UNSET` | 创建时间。 |
| `result.template.status` | `PublicTemplateStatusInfo` | 始终为 `UNSET` | 构建状态和失败原因。 |
| `result.template.template_type` | `str` | 始终为 `UNSET` | 模板类型。 |
| `result.template.profiles` | `list[TemplateProfileInfo]` | 多规格模板返回 | 本次成功创建的各档，默认档排第一。 |
| `result.template.profiles[i].cpu` | `int` 或 `float` | 必返 | CPU 核数。 |
| `result.template.profiles[i].memory_size` | `int` | 必返 | 内存 MB。 |
| `result.template.profiles[i].cloud_name` | `str` | 必返 | 该档的云模板名。 |
| `result.template.profiles[i].template_id` | `str` | 必返 | 本次创建该档返回的真实 ID。 |
| `result.template.profiles[i].status` | `PublicTemplateStatusInfo` | 为 `UNSET` | 构建状态由 `Template.get_info` 返回。 |

去重后共 10 档时，默认档取得 ID 后提交其余 9 档。创建成功后可读取各档 ID，构建状态用 `Template.get_info` 查询。任一档创建失败，整次调用失败。服务明确拒绝默认档时，SDK 抛出原错误。默认档创建结果无法确认或其他档创建失败时，SDK 抛出 `TemplateOperationError`。如果取得了默认档的 ID，可读 `exc.template_id`。 需要核对资源时，`exc.remaining_template_ids` 是可能仍在的 ID，`exc.failed_template_id`、`exc.missing_sizes`、`exc.creation_marker` 分别是已知失败目标、未查到的规格和本次创建标记。`exc.causes` 和 `exc.request_ids` 保留底层错误和已有请求 ID。

模板对象 `result.template` 可读取 `api_metadata`（响应信息）和 `extra_fields`（附加字段）。

**创建使用 OCI 源镜像的普通模板**

用本地域可拉取的镜像地址替换 `image`。本次创建关闭了镜像复制。示例读取响应状态、模板 ID 和请求 ID。

**调用**

```python
from uuid import uuid4

name = "sdkrev" + uuid4().hex[:12]
result = client.Template.create(
    team_id=team_id,
    name=name,
    build_config={
        "image": image, "registry_type": "oci", "os_type": "linux-amd64",
        "copy": {"enabled": False},
    },
    resource_tags=[{"tag_key": "sdk-review", "tag_value": name}],
    request_timeout=18,
)
print(result.api_metadata.status_code, isinstance(result.template.template_id, str),
      isinstance(result.api_metadata.request_id, str))
```

**实际输出**

```text
200 True True
```

**多规格调用**

```python
result = client.Template.create(
    name=template_name, team_id=team_id,
    runtime_config={"cpu": 1, "memory_size": 2048},
    build_config={"image": image},
)
template_id = result.template.template_id
```

### `Template.update`

**入参**

运行配置、构建配置和 `qos` 可以单独提交，也可合并更新。省略的字段不发送。运行和构建配置中，类型包含 `None` 的字段可显式提交 JSON `null`，例如 `build_config={"registry_config": None}`。服务决定是否接受该值以及是否清除已有设置。对 Layer 调用更新时，服务返回本次写入结果或错误。

传入多规格模板中任一档的 ID 会更新所有档的共同配置。各档保留原有规格，即使使用 `[]` 只创建了默认档，也请省略 CPU 和内存，并避免将整个 `runtime_config` 设为 `None`。任一档更新失败时，SDK 停止提交后续档并抛出 `TemplateOperationError`。

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `template_id` | `str` | 必填 | 要更新的模板 ID。需要 `sandbox:GetTemplate`、`sandbox:UpdateTemplate`，两档及以上还需 `sandbox:ListTemplates` |
| `team_id` | `str` | 必填 | Team ID |
| `runtime_config` | `TemplateRuntimeUpdateConfig / None` | 非必填 | 只传要修改的字段。用 `allowed_vpcs=[]` 请求清除绑定，也可传 VPC ID 列表 |
| `runtime_config["cpu"]` | `int / float / None` | 非必填 | 新的 vCPU 核数。对未使用规格清单创建的模板，`0.1` 或 `2.5` 等数值按原值提交，由服务决定可用规格 |
| `runtime_config["memory_size"]` | `int / None` | 非必填 | 新的内存容量（MB），例如 `8192`。服务决定可用规格 |
| `runtime_config["sandbox_config"]["generation"]` | `int` | 非必填 | 普通模板的实例代际，1 表示一代，2 表示二代。省略时保持原有代际。 |
| `runtime_config["lifecycle_hook_config"]` | `TemplateLifecycleHookConfigOptions` | 非必填 | 提交 Sandbox 销毁前执行的 `pre_stop` 配置。见[配置示例](#配置销毁前的钩子) |
| `runtime_config["lifecycle_hook_config"]["pre_stop"]["exec"]["command"]` | `list[str]` | 非必填 | 设置 `pre_stop` 时必填。首项为可执行文件，其余项为参数 |
| `runtime_config["lifecycle_hook_config"]["pre_stop"]["timeout_seconds"]` | `int / None` | 非必填 | 钩子的执行超时，单位秒。省略或传 `None` 时，服务文档给出的默认值为 3 秒。 |
| `build_config` | `TemplateBuildUpdateConfig / None` | 非必填 | 可单独或组合提交源镜像设置和各构建动作。`None` 发送 `null`，`{}` 发送空对象。显式 `copy={}`、`envd_inject={}` 和布尔 `False` 均按原值提交 |
| `build_config["registry_type"]` | `str` | 非必填 | 源镜像仓库类型，可取 `oci`、`acr`、`acree`。 |
| `build_config["acr_instance_id"]` | `str` | 非必填 | 要更新的源 ACR 企业版实例 ID。可以单独更新仓库类型或实例 ID。 |
| `build_config["os_type"]` | `str` | 非必填 | 要更新的操作系统类型，例如 `linux-amd64`。 |
| `build_config["copy"]` | `TemplateImageCopyUpdateConfig` | 非必填 | 镜像复制目标。目标镜像、仓库凭据、TLS 和网络均独立于源仓库。 |
| `build_config["envd_inject"]["enabled"]` | `bool` | 非必填 | 是否请求注入 envd，可显式传 `False` |
| `qos` | `str` | 非必填 | 模板订阅计划，如 `eco`、`std`、`pro`。可用值由服务决定。 |
| `request_timeout` | `float / None` | 非必填 | 本次请求的超时秒数 |
| `api_headers` | `dict[str, str] / None` | 非必填 | 附加请求头 |

| 配置类型 | 字段与类型 |
| --- | --- |
| `TemplateRuntimeUpdateConfig` | `cpu: int / float / None`、`memory_size: int / None`（MB）、`disk_size: int / None`（MB）、`allow_internet_access: bool / None`、`egress_vpc_config: PublicUpdateTemplateVPCConfigOptions / None`、`allowed_vpcs: list[str] / None`、`sandbox_config: TemplateGenerationConfigOptions`、`log_config: PublicUpdateTemplateLogConfigOptions / None`、`lifecycle_hook_config: TemplateLifecycleHookConfigOptions` |
| `TemplateGenerationConfigOptions` | `generation: int` |
| `TemplateEnvdInjectConfigOptions` | `enabled: bool` |
| `PublicUpdateTemplateVPCConfigOptions` | `vpc_id: str / None`、`security_group_id: str / None`、`v_switch_ids: list[str] / None`、`role: str / None` |
| `PublicUpdateTemplateLogConfigOptions` | `project: str / None`、`logstore: str / None` |
| `TemplateBuildUpdateConfig` | `image: str / None`、`network_config: PublicUpdateTemplateBuildNetworkConfigOptions / None`、`registry_config: PublicUpdateTemplateRegistryConfigOptions / None`、`start_command: str / None`、`ready_command: str / None`、`steps: list[TemplateBuildStepOptions] / None`、`install_storage_clients: bool / None`、`registry_type: str`、`acr_instance_id: str`、`os_type: str`、`envd_inject: TemplateEnvdInjectConfigOptions`、`copy: TemplateImageCopyUpdateConfig` |
| `PublicUpdateTemplateBuildNetworkConfigOptions` | `vpc_id: str / None`、`v_switch_id: str / None`、`security_group_id: str / None` |
| `PublicUpdateTemplateRegistryConfigOptions` | `auth_config: PublicUpdateTemplateRegistryAuthConfigOptions / None`、`cert_config: PublicUpdateTemplateRegistryCertConfigOptions / None` |
| `PublicUpdateTemplateRegistryAuthConfigOptions` | `user_name: str / None`、`password: str / None` |
| `PublicUpdateTemplateRegistryCertConfigOptions` | `insecure: bool / None` |
| `TemplateBuildStepOptions` | `type: str`、`args: list[str]`。常见指令有 `USER`、`WORKDIR`、`ENV` 和 `RUN`。省略 `type` 时不发送该字段，`{"type": ""}` 传空字符串。指令是否支持由服务判断。 |
| `TemplateImageCopyUpdateConfig` | `enabled: bool`（关闭复制传 `False`）、`image: str`（要更新的目标地址）、`registry_type: str`（`oci`、`acr`、`acree`）、`acr_instance_id: str`（目标 ACR 企业版实例 ID）、`registry_config: TemplateCopyRegistryConfig` |
| `TemplateCopyRegistryConfig` | `auth_config: CreateTemplateRegistryAuthConfigOptions`（目标仓库用户名和密码）、`cert_config: CreateTemplateRegistryCertConfigOptions`（TLS）、`network_config: CreateTemplateBuildNetworkConfigOptions`（目标 VPC、交换机和安全组） |
| `CreateTemplateRegistryAuthConfigOptions` | `user_name: str`、`password: str` |
| `CreateTemplateRegistryCertConfigOptions` | `insecure: bool` |
| `CreateTemplateBuildNetworkConfigOptions` | `vpc_id: str`、`v_switch_id: str`、`security_group_id: str` |


同一请求无法同时将对象设为 `null` 并设置其子字段。以下两种组合会在发送请求前抛出 `PreviewUnsupportedError`。

- 更换源镜像、仓库、构建网络、操作系统、启动命令、就绪命令或步骤时，请省略 `runtime_config` 或传配置字典。这些参数会写入 `runtimeConfig.sandboxConfig`，无法与 `runtime_config=None` 同时发送。
- 在 `build_config` 中传入 `registry_config=None`，同时填写 `network_config`。构建网络属于源仓库配置。

**出参**　`TemplateUpdateResult`。

| 出参字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.template` | `TemplateInfo` | 必返 | 模板信息。 |
| `result.code` | `str` 或 `None` | 未返回时为 `None` | 业务结果码。 |
| `result.message` | `str` 或 `None` | 未返回时为 `None` | 业务结果说明。 |
| `result.request_id` | `str` 或 `None` | 未返回时为 `None` | 请求 ID。正文省略时取响应头。 |
| `result.api_metadata` | `ApiMetadata` | 必返 | 本次请求的响应信息。 |
| `result.api_metadata.status_code` | `int` | 必返 | HTTP 响应状态码。 |
| `result.api_metadata.headers` | `dict[str, str]` | 必返 | 响应头，可为空。认证和令牌相关的头已过滤。 |
| `result.api_metadata.request_id` | `str` | 可缺 | 请求 ID。 |
| `result.api_metadata.template_writes` | `tuple[TemplateWriteReceipt, ...]` | 多规格写入有回执时 | 每条包含 `action`、已取得的 `template_id`、服务返回的 `request_id` 和 `status_code`。部分失败从 `TemplateOperationError.template_writes` 读取 |
| `result.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 空映射。 |
| `result.extra_fields` | `dict[str, Any]` | 必返 | 服务返回的其他字段，可为空字典。 |

| 出参字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.template.template_id` | `str` | 必返 | 单规格模板的 ID，或多规格模板默认档的 ID。 |
| `result.template.name` | `str` | 多规格模板返回 | 创建时填写的公开名称。 |
| `result.template.team_id` | `str` | 始终为 `UNSET` | 模板所属的 Team ID。 |
| `result.template.team_name` | `str` | 始终为 `UNSET` | 模板所属的 Team 名称。 |
| `result.template.resource_group_id` | `str` | 始终为 `UNSET` | 资源组 ID。 |
| `result.template.resource_tags` | `list[TemplateInfoResourceTagsItem]` | 始终为 `UNSET` | 资源标签。 |
| `result.template.runtime_config` | `PublicTemplateRuntimeConfigInfo` | 始终为 `UNSET` | 模板的资源与网络配置。 |
| `result.template.build_config` | `PublicTemplateBuildConfigInfo` | 始终为 `UNSET` | 镜像及构建配置。 |
| `result.template.created_time` | `str` | 始终为 `UNSET` | 创建时间。 |
| `result.template.status` | `PublicTemplateStatusInfo` | 始终为 `UNSET` | 构建状态和失败原因。 |
| `result.template.template_type` | `str` | 始终为 `UNSET` | 模板类型。 |
| `result.template.profiles` | `list[TemplateProfileInfo]` | 为 `UNSET` | 各档的 ID 和状态可用 `Template.get_info` 读取。 |

模板对象 `result.template` 可读取 `api_metadata`（响应信息）和 `extra_fields`（附加字段）。

**调用**

```python
result = client.Template.update(
    template_id, team_id=team_id, runtime_config={"memory_size": 3072},
)
print(type(result).__name__, {"template_id": result.template.template_id})
```

**实际输出**

```text
TemplateUpdateResult {'template_id': '<template-id>'}
```

**修改普通模板的镜像设置**

以下调用使用创建该模板时的源镜像地址，明确源仓库类型、系统类型和复制设置。

```python
updated = client.Template.update(
    template_id, team_id=team_id,
    build_config={
        "image": image, "registry_type": "oci", "os_type": "linux-amd64",
        "copy": {"enabled": False},
    },
    request_timeout=16,
)
print(updated.api_metadata.status_code, bool(updated.request_id))
```

**实际输出**

```text
200 True
```

同一模板只更新 `os_type="linux-amd64"` 时也返回了 HTTP 200。单独提交 `copy={"enabled": False}` 时，杭州服务返回 HTTP 400、业务码 `InvalidParameter`；可从 `CloudApiError.request_id` 取得该请求的 ID。

### `Template.delete`

传入多规格模板中任一档的 ID 会删除同一次创建的所有档，最后删除默认档。普通模板只删除传入 ID 对应的模板。读取模板详情失败时，SDK 抛出查询错误，不发送删除请求。

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `template_id` | `str` | 必填 | 要删除的模板 ID。需要 `sandbox:GetTemplate`、`sandbox:DeleteTemplate`，两档及以上还需 `sandbox:ListTemplates`。仍被引用的 Layer 可能无法删除 |
| `team_id` | `str` | 必填 | Team ID |
| `request_timeout` | `float / None` | 非必填 | 本次请求的超时秒数 |
| `api_headers` | `dict[str, str] / None` | 非必填 | 附加请求头 |

**出参**　`OperationSuccessResult`。单规格删除可返回空字典 `{}`。多规格删除成功时返回默认档的删除结果。只要有一档缺少删除确认，整次删除抛出 `TemplateOperationError`；已知默认档 ID 在 `exc.template_id`，原始错误在 `exc.__cause__`。

| 出参字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.code` | `str` 或 `None` | 未返回时为 `None` | 业务结果码。 |
| `result.message` | `str` 或 `None` | 未返回时为 `None` | 业务结果说明。 |
| `result.request_id` | `str` 或 `None` | 未返回时为 `None` | 请求 ID。正文省略时取响应头。 |
| `result.api_metadata` | `ApiMetadata` | 必返 | 本次请求的响应信息。 |
| `result.api_metadata.status_code` | `int` | 必返 | HTTP 响应状态码。 |
| `result.api_metadata.headers` | `dict[str, str]` | 必返 | 响应头，可为空。认证和令牌相关的头已过滤。 |
| `result.api_metadata.request_id` | `str` | 可缺 | 请求 ID。 |
| `result.api_metadata.template_writes` | `tuple[TemplateWriteReceipt, ...]` | 多规格写入有回执时 | 每条包含 `action`、已取得的 `template_id`、服务返回的 `request_id` 和 `status_code`。部分失败从 `TemplateOperationError.template_writes` 读取 |
| `result.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 空映射。 |
| `result.extra_fields` | `dict[str, Any]` | 必返 | 服务若返回正文中的 `success`、`httpStatusCode`，用 `result.extra_fields["success"]`、`result.extra_fields["httpStatusCode"]` 读取。 |

**调用**

```python
result = client.Template.delete(template_id, team_id=team_id)
print(type(result).__name__, {"code": result.code, "message": result.message})
```

**实际输出**

```text
OperationSuccessResult {'code': '200', 'message': 'success'}
```

### `Template.list_available`

按页读取当前 Team 在该地域可见的物理模板。使用 RAM 模板列表可按公开名称前缀和资源标签筛选，或查看多规格模板。

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | 当前 Key 绑定的 Team ID。使用 RAM 查找已有 Key 时用于限定 Team |
| `limit` | `int / None` | 非必填 | 省略时由服务决定。传入整数时按原值发送，包括 0 和负数 |
| `next_token` | `str / None` | 非必填 | 使用上一页返回的游标 |
| `request_timeout` | `float / None` | 非必填 | 本次请求超时秒数 |
| `api_headers` | `dict[str, str] / None` | 非必填 | 附加业务请求头 |

**出参**　`AvailableResourcePage`。

| 出参字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `page.items` | `list[dict[str, Any]]` | 必返 | 可为空列表。每项都包含非空的 `templateID` 字符串，其他字段按服务返回读取 |
| `page.next_token` | `str / None` | 可缺 | 取自响应头 `X-Next-Token`。缺省为 `None`。缺省或空字符串表示已结束 |
| `page.api_metadata` | `ApiMetadata` | 必返 | 本次 HTTP 状态和公共响应头。服务提供请求 ID 时可从这里读取 |

从 `page.api_metadata.request_id` 取得本次请求 ID。每项的 `templateID` 可用于启动实例。杭州回包还提供了 `aliases`、`names`、`public`、`cpuCount`、`memoryMB`、`diskSizeMB`、`buildID`、`buildStatus`、`buildCount`、`spawnCount`、`envdVersion`、`createdAt`、`updatedAt`、`lastSpawnedAt`、`createdBy`、`accountID`、`userID`。请按字段是否存在读取。

**调用及输出**

```python
page = client.Template.list_available(team_id=team_id, limit=1)
print(len(page.items), bool(page.next_token), page.api_metadata.status_code)
```

在杭州运行该示例得到以下输出。

```text
1 True 200
```

创建多档后，可从同一次返回取出每档的真实 ID。创建时可用 `AGENT_SANDBOX_TEMPLATE_PROFILES` 替换内置三档，`runtime_config` 中填写的默认档始终保留。[自定义规格](#自定义规格) · [调用和实际返回](#调用和实际返回)

### `Template.exists`

按模板名称查看别名是否存在。模板别名和构建标签由地域 Team Key 网关管理。可在 `AgentSandbox` 上指定该 Team 的 Key，或用具有读取权限的 RAM 凭据查找已有 Key。用 `client.with_options(...)` 设置该次调用的网关、身份、代理、超时、日志等选项。异步调用例如 `await client.AsyncTemplate.exists(name, team_id=team_id)`。

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `name` | `str` | 必填 | 模板在地域目录中的别名，可以包含命名空间 |
| `team_id` | `str` | 必填 | 执行本次操作的 Team ID |
| `request_timeout` | `float / None` | 非必填 | 本次 HTTP 请求超时秒数 |
| `api_headers` | `dict[str, str] / None` | 非必填 | 本次请求的附加业务头 |

**出参**　`bool`。已存在返回 `True`，别名查询返回 404 时为 `False`。仅别名查询本身返回 403 时按 E2B 规则为 `True`。读取凭据失败会抛异常。布尔值不携带成功请求 ID，有服务错误时可从 `CloudApiError.request_id` 读取。


**调用及输出**

```python
print(client.Template.exists(alias, team_id=team_id))
```

杭州已有别名的查询输出如下。

```text
True
```

### `Template.alias_exists`

按别名执行与 `Template.exists` 相同的查询。

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `alias` | `str` | 必填 | 模板在地域目录中的别名，可以包含命名空间 |
| `team_id` | `str` | 必填 | 执行本次操作的 Team ID |
| `request_timeout` | `float / None` | 非必填 | 本次 HTTP 请求超时秒数 |
| `api_headers` | `dict[str, str] / None` | 非必填 | 本次请求的附加业务头 |

**出参**　`bool`。已存在返回 `True`，别名查询返回 404 时为 `False`。仅别名查询本身返回 403 时按 E2B 规则为 `True`。读取凭据失败会抛异常。布尔值不携带成功请求 ID，有服务错误时可从 `CloudApiError.request_id` 读取。


**调用及输出**

```python
print(client.Template.alias_exists(alias, team_id=team_id))
```

杭州已有别名的查询输出如下。

```text
True
```

### `Template.build`

提交构建配置并等待构建。回调按顺序接收提交消息和构建日志。当服务报告 `ready` 或 `error` 时，SDK 读完剩余日志，再返回结果或抛出异常。异常保留构建失败原因及该次状态查询的请求 ID。收到其他状态字符串时，SDK 继续轮询。

`request_timeout` 限制单次 HTTP 请求。要自行控制轮询间隔或总等待时间，请用 [`build_in_background`](#templatebuild_in_background) 提交，再调用 [`get_build_status`](#templateget_build_status) 查询。停止轮询不会取消云端构建。

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `template` | `FinalTemplateRecipe / E2B 模板对象` | 必填 | 用 `client.Template()` 构造构建配置，也可传入固定版 E2B 构建配置。提交构建配置中的镜像、步骤、启动命令和就绪命令 |
| `name` | `str / None` | 非必填 | 模板名称，支持 `name:tag`。省略、传 `None` 或空字符串且填写了 `alias` 时改用 `alias`。两项均省略时不发送名称；仅显式传空字符串时原样发送 |
| `alias` | `str / None` | 非必填 | 兼容名称。`name` 省略、为 `None` 或空字符串时使用本值；两项均省略时不发送名称，显式空字符串原样发送 |
| `tags` | `list[str] / None` | 非必填 | 要指定的构建标签。空列表按原值提交 |
| `cpu_count` | `int`、`float` 或 `None` | 非必填 | 构建模板的 vCPU 核数，可含小数。服务决定可用规格 |
| `memory_mb` | `int / None` | 非必填 | 内存大小，单位 MiB |
| `min_free_disk_mb` | `int / None` | 非必填 | 构建后请求的最小可用磁盘空间，单位 MiB。传 0 时向服务发送 0 |
| `skip_cache` | `bool` | 非必填 | 跳过构建缓存，默认 False |
| `on_build_logs` | `Callable[[LogEntry], None] / None` | 非必填 | 每次回调可读 timestamp、level、message |
| `team_id` | `str` | 必填 | 执行构建的 Team ID |
| `request_timeout` | `float / None` | 非必填 | 每笔 HTTP 请求的超时秒数。文件上传单独缺省为 1 小时 |
| `api_headers` | `dict[str, str] / None` | 非必填 | 发往地域控制网关的附加 HTTP 请求头 |

**出参**　`TemplateBuildResult`。

| 出参字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.template_id` | `str` | 必返 | 申请构建时返回的模板 ID |
| `result.build_id` | `str` | 必返 | 申请构建时返回的构建 ID |
| `result.name` | `str` | 必返 | 本次提交的模板名称；未提交名称时为空字符串 |
| `result.alias` | `str` | 必返 | 本次提交的名称，与 `name` 相同 |
| `result.tags` | `list[str]` | 必返 | 网关回复的构建标签 |
| `result.extra_fields` | `dict[str, Any]` | 必返 | 申请构建回包的其他字段，包括服务实际返回的 names、aliases 和 public |
| `result.request_metadata` | `ApiMetadata` | 必返 | 第一次 POST 申请构建的响应信息。通过 request_id、status_code、headers 读取 |
| `result.api_metadata` | `ApiMetadata` | 必返 | 第二次 POST 启动构建的响应信息 |
| `result.api_metadata.status_code` | `int` | 必返 | 启动请求的 HTTP 状态码 |
| `result.api_metadata.request_id` | `str` | 可缺 | 启动请求 ID |
| `result.api_metadata.headers` | `dict[str, str]` | 必返 | 可公开的响应头 |
| `result.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 该路由无外层信封时为空 |

**调用及输出**

```python
recipe = client.Template().from_image(image)
result = client.Template.build(recipe, name, team_id=team_id)
print(result.request_metadata.status_code, result.api_metadata.status_code,
      bool(result.template_id), bool(result.build_id), bool(result.api_metadata.request_id))
```

杭州的一次从普通镜像提交的构建输出如下。同步和异步调用均在 4.5 秒后返回，之后按两个 ID 查询得到 ready 和 6 条结构化日志。

```text
202 202 True True True
```

带文件的构建配置会向地域服务查询文件缓存。需要上传时，SDK 仅向指定地址递交文件归档和服务签发的上传请求头。启动请求或状态查询失败后，可从 `CloudApiError.template_id`、`build_id` 取得已分配的 ID，并用 `request_id` 查询失败的请求。在杭州，带 COPY 步骤的构建配置曾命中缓存，随后启动返回 400 和服务消息 “steps are not supported without steps-to-start-command”。

### `Template.build_in_background`

服务接受启动请求后立即返回模板 ID 和构建 ID。后台模式的回调只接收提交阶段的消息。用这两个 ID 调用 [`get_build_status`](#templateget_build_status) 查询状态和日志。

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `template` | `FinalTemplateRecipe / E2B 模板对象` | 必填 | 用 `client.Template()` 构造构建配置，也可传入固定版 E2B 构建配置。提交构建配置中的镜像、步骤、启动命令和就绪命令 |
| `name` | `str / None` | 非必填 | 模板名称，支持 `name:tag`。省略、传 `None` 或空字符串且填写了 `alias` 时改用 `alias`。两项均省略时不发送名称；仅显式传空字符串时原样发送 |
| `alias` | `str / None` | 非必填 | 兼容名称。`name` 省略、为 `None` 或空字符串时使用本值；两项均省略时不发送名称，显式空字符串原样发送 |
| `tags` | `list[str] / None` | 非必填 | 要指定的构建标签。空列表按原值提交 |
| `cpu_count` | `int`、`float` 或 `None` | 非必填 | 构建模板的 vCPU 核数，可含小数。服务决定可用规格 |
| `memory_mb` | `int / None` | 非必填 | 内存大小，单位 MiB |
| `min_free_disk_mb` | `int / None` | 非必填 | 构建后请求的最小可用磁盘空间，单位 MiB。传 0 时向服务发送 0 |
| `skip_cache` | `bool` | 非必填 | 跳过构建缓存，默认 False |
| `on_build_logs` | `Callable[[LogEntry], None] / None` | 非必填 | 每次回调可读 timestamp、level、message |
| `team_id` | `str` | 必填 | 执行构建的 Team ID |
| `request_timeout` | `float / None` | 非必填 | 每笔 HTTP 请求的超时秒数。文件上传单独缺省为 1 小时 |
| `api_headers` | `dict[str, str] / None` | 非必填 | 发往地域控制网关的附加 HTTP 请求头 |

**出参**　`TemplateBuildResult`。

| 出参字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.template_id` | `str` | 必返 | 申请构建时返回的模板 ID |
| `result.build_id` | `str` | 必返 | 申请构建时返回的构建 ID |
| `result.name` | `str` | 必返 | 本次提交的模板名称；未提交名称时为空字符串 |
| `result.alias` | `str` | 必返 | 本次提交的名称，与 `name` 相同 |
| `result.tags` | `list[str]` | 必返 | 网关回复的构建标签 |
| `result.extra_fields` | `dict[str, Any]` | 必返 | 申请构建回包的其他字段，包括服务实际返回的 names、aliases 和 public |
| `result.request_metadata` | `ApiMetadata` | 必返 | 第一次 POST 申请构建的响应信息。通过 request_id、status_code、headers 读取 |
| `result.api_metadata` | `ApiMetadata` | 必返 | 第二次 POST 启动构建的响应信息 |
| `result.api_metadata.status_code` | `int` | 必返 | 启动请求的 HTTP 状态码 |
| `result.api_metadata.request_id` | `str` | 可缺 | 启动请求 ID |
| `result.api_metadata.headers` | `dict[str, str]` | 必返 | 可公开的响应头 |
| `result.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 该路由无外层信封时为空 |

**调用及输出**

```python
recipe = client.Template().from_image(image)
result = client.Template.build_in_background(recipe, name, team_id=team_id)
print(result.request_metadata.status_code, result.api_metadata.status_code,
      bool(result.template_id), bool(result.build_id), bool(result.api_metadata.request_id))
```

杭州的一次从普通镜像提交的输出如下。同步和异步调用均在 0.6 秒后返回，随后按两个 ID 查询得到 building 和 2 条结构化日志。

```text
202 202 True True True
```

带文件的构建配置会向地域服务查询文件缓存。需要上传时，SDK 仅向指定地址递交文件归档和服务签发的上传请求头。启动请求或状态查询失败后，可从 `CloudApiError.template_id`、`build_id` 取得已分配的 ID，并用 `request_id` 查询失败的请求。在杭州，带 COPY 步骤的构建配置曾命中缓存，随后启动返回 400 和服务消息 “steps are not supported without steps-to-start-command”。

### `Template.get_build_status`

每次调用查询一次构建状态和日志，按原值返回状态字符串。可直接使用 `build_in_background` 返回的 `template_id` 和 `build_id`，也可以从 `Template.list_available(...).items` 读取 `templateID` 和 `buildID`。

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `template_id` | `str` | 必填 | 模板 ID 或地域目录支持的名称 |
| `build_id` | `str` | 必填 | 该模板的构建 ID |
| `logs_offset` | `int / None` | 非必填 | 构建日志偏移。省略沿用服务默认值，0 发给服务 |
| `team_id` | `str` | 必填 | 执行本次操作的 Team ID |
| `request_timeout` | `float / None` | 非必填 | 本次 HTTP 请求超时秒数 |
| `api_headers` | `dict[str, str] / None` | 非必填 | 本次请求的附加业务头 |

**出参**　`TemplateBuildStatusResult`。

| 出参字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.template_id` | `str` | 必返 | 服务返回的模板 ID |
| `result.build_id` | `str` | 必返 | 本次查询的构建 ID |
| `result.status` | `str` | 必返 | 构建状态 |
| `result.logs` | `list[str]` | 必返 | 服务返回的文本日志列表 |
| `result.log_entries` | `list[dict[str, Any]]` | 必返 | 结构化日志条目，保留原字段 |
| `result.reason` | `dict[str, Any] / None` | 可缺 | 构建状态原因。省略时为 UNSET |
| `result.extra_fields` | `dict[str, Any]` | 必返 | 其他返回字段 |
| `result.api_metadata` | `ApiMetadata` | 必返 | 本次 HTTP 请求的响应信息 |
| `result.api_metadata.status_code` | `int` | 必返 | 本次 HTTP 状态码 |
| `result.api_metadata.request_id` | `str` | 可缺 | 服务返回的请求 ID |
| `result.api_metadata.headers` | `dict[str, str]` | 必返 | 可公开的响应头 |
| `result.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 该路由没有外层信封字段，映射为空 |

**调用及输出**

```python
result = client.Template.get_build_status(template_id, build_id, team_id=team_id, logs_offset=0)
print(result.status, len(result.log_entries), result.api_metadata.status_code, bool(result.api_metadata.request_id))
```

杭州一次已就绪构建的查询输出如下。

```text
ready 3 200 True
```

### `Template.get_tags`

查询 `default` 对应的源构建时，把模板的物理 ID 传给 `template_id`。查询新分配的标签时，改传同一模板的名称，省略 `:标签` 后缀。杭州同一个模板按 ID 只查到 `default`，按名称能查到新增标签。两次查询中 `default` 的 `buildID` 可能不同。

核对新增标签时，将它的 `buildID` 与源构建 ID 及分配回执中的构建 ID 比较。杭州服务曾接受带有未分配或已移除标签的实例创建请求，仅凭创建成功无法确定实例使用了哪个构建。

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `template_id` | `str` | 必填 | 物理 ID 用于查源构建，模板名称用于查新增或已移除的标签 |
| `team_id` | `str` | 必填 | 执行本次操作的 Team ID |
| `request_timeout` | `float / None` | 非必填 | 本次 HTTP 请求超时秒数 |
| `api_headers` | `dict[str, str] / None` | 非必填 | 本次请求的附加业务头 |

**出参**　`TemplateTagsResult`。每项保留服务返回的字典，额外键也可读取。

| 出参字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.items` | `list[dict[str, Any]]` | 必返 | 该模板的构建标签列表，可为空 |
| `result.items[i]["tag"]` | `str` | 必返 | 构建标签名 |
| `result.items[i]["buildID"]` | `str` | 必返 | 对应的构建 ID |
| `result.items[i]["createdAt"]` | `str` | 必返 | 服务返回的创建时间字符串 |
| `result.api_metadata` | `ApiMetadata` | 必返 | 本次 HTTP 请求的响应信息 |
| `result.api_metadata.status_code` | `int` | 必返 | 本次 HTTP 状态码 |
| `result.api_metadata.request_id` | `str` | 可缺 | 服务返回的请求 ID |
| `result.api_metadata.headers` | `dict[str, str]` | 必返 | 可公开的响应头 |
| `result.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 该路由没有外层信封字段，映射为空 |

**调用及输出**

```python
source = client.Template.get_tags(template_id, team_id=team_id)
source_id = next((t["buildID"] for t in source.items if t["tag"] == "default"), None)
result = client.Template.get_tags(template_name, team_id=team_id)
matches = any(t["tag"] == "staging" and t["buildID"] == source_id for t in result.items)
print(len(result.items), result.api_metadata.status_code, bool(result.api_metadata.request_id), matches)
```

杭州一次查询中，模板有默认标签和四个新增标签。最后一项表示 `staging` 指向按物理 ID 查到的源构建。

```text
5 200 True True
```

### `Template.assign_tags`

给已有构建指定一个或多个标签。

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `target_name` | `str` | 必填 | 指向已有构建的模板名，例如 name:tag |
| `tags` | `str / list[str]` | 必填 | 本次要添加的标签，列表保持原顺序 |
| `team_id` | `str` | 必填 | 执行本次操作的 Team ID |
| `request_timeout` | `float / None` | 非必填 | 本次 HTTP 请求超时秒数 |
| `api_headers` | `dict[str, str] / None` | 非必填 | 本次请求的附加业务头 |

**出参**　`AssignedTemplateTags`。

| 出参字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.build_id` | `str` | 必返 | 服务为该次变更返回的构建 ID |
| `result.tags` | `list[str]` | 必返 | 服务返回的标签 |
| `result.extra_fields` | `dict[str, Any]` | 必返 | 其他返回字段 |
| `result.api_metadata` | `ApiMetadata` | 必返 | 本次 HTTP 请求的响应信息 |
| `result.api_metadata.status_code` | `int` | 必返 | 本次 HTTP 状态码 |
| `result.api_metadata.request_id` | `str` | 可缺 | 服务返回的请求 ID |
| `result.api_metadata.headers` | `dict[str, str]` | 必返 | 可公开的响应头 |
| `result.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 该路由没有外层信封字段，映射为空 |

**调用及输出**

```python
result = client.Template.assign_tags(f"{template_name}:default", ["staging"], team_id=team_id)
print(result.api_metadata.status_code, bool(result.api_metadata.request_id))
```

杭州的同步和异步调用均得到下列回执。返回标签含传入值，构建 ID 与目标构建相同。核对时，按[模板名称查询标签](#templateget_tags)，将对应条目的 `buildID` 与 `result.build_id` 比较。

```text
201 True
```

### `Template.remove_tags`

移除调用方指定的构建标签。

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `name` | `str` | 必填 | 地域目录中的模板名 |
| `tags` | `str / list[str]` | 必填 | 要移除的一个或多个标签 |
| `team_id` | `str` | 必填 | 执行本次操作的 Team ID |
| `request_timeout` | `float / None` | 非必填 | 本次 HTTP 请求超时秒数 |
| `api_headers` | `dict[str, str] / None` | 非必填 | 本次请求的附加业务头 |

**出参**　`OperationSuccessResult`。成功响应无业务字段。

| 出参字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.code` | `str / None` | 可缺 | 空响应为 None |
| `result.message` | `str / None` | 可缺 | 空响应为 None |
| `result.request_id` | `str / None` | 可缺 | 服务返回的请求 ID |
| `result.extra_fields` | `dict[str, Any]` | 必返 | 空响应为空映射 |
| `result.api_metadata` | `ApiMetadata` | 必返 | 本次 HTTP 请求的响应信息 |
| `result.api_metadata.status_code` | `int` | 必返 | 本次 HTTP 状态码 |
| `result.api_metadata.request_id` | `str` | 可缺 | 服务返回的请求 ID |
| `result.api_metadata.headers` | `dict[str, str]` | 必返 | 可公开的响应头 |
| `result.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 该路由没有外层信封字段，映射为空 |

**调用及输出**

```python
result = client.Template.remove_tags(template_name, ["staging"], team_id=team_id)
print(result.api_metadata.status_code, bool(result.api_metadata.request_id))
```

杭州的同步和异步调用均得到下列回执。再次按模板名称查询标签，清单中已没有本次移除的标签。

```text
204 True
```

<a id="编写构建配方"></a>

<a id="模板构建配方"></a>

### 用代码定义模板构建步骤

通过 `client.Template()` 等方法选择基础镜像、添加构建步骤，并设置启动和就绪命令，生成可提交的模板构建配置。这些调用在本机准备配置；调用 `client.Template.create(..., build_config=...)`、`build` 或 `build_in_background` 时才向服务提交构建。后文的 `recipe` 是保存这些设置的变量，类型为 `TemplateRecipe` 或 `FinalTemplateRecipe`。

就绪检查在模板的实例中运行。可以把下面任意一个 `ReadyCmd` 直接传给 `recipe.set_ready_cmd(...)` 或 `recipe.set_start_cmd(start, ...)`。从 `agent_sandbox_sdk` 导入所需函数。

| 就绪条件 | 调用 |
| --- | --- |
| 文件存在 | `wait_for_file("/srv/ready")` |
| 监听指定端口 | `wait_for_port(8080)` |
| 进程匹配名称 | `wait_for_process("worker")` |
| 等待一段时间 | `wait_for_timeout(2500)`，毫秒向下取整到秒，最短一秒 |
| URL 返回指定 HTTP 状态 | `wait_for_url("http://localhost:8080/health", status_code=204)`，省略状态码时为 200 |

可用 `cmd.get_cmd()` 查看命令。端口、进程、URL 检查分别需要镜像中提供 `ss`、`pgrep`、`curl` 和 `grep`。

<a id="镜像构建步骤与配方导出"></a>

#### 基础镜像、构建步骤与配置导出

地域构建通过 `client.Template.build` 或 `build_in_background` 接收构建配置。需要准备本机文件时，先用 `builder = client.Template(file_context_path=".", file_ignore_patterns=["**/*.tmp"])` 指定上下文。异步入口接受相同参数。省略路径时使用调用者的代码目录，省略忽略规则时仍会读取上下文的 `.dockerignore`。

| 构建配置方法 | 输入与作用 |
| --- | --- |
| `builder.from_template(template)` | 从已有模板 ID 或别名开始构建。生成的 JSON 保留 `fromTemplate`，该来源无法导出为 Dockerfile。 |
| `builder.from_dockerfile(dockerfile_content_or_path)` | 读取本机 Dockerfile 路径或解析直接传入的文本，支持单一构建阶段，含 `FROM image AS name`。引号内包含空格和等号的 ENV 值可能被拆分，请通过 `set_envs` 直接传入。 |
| `builder.from_aws_registry(image, access_key_id, secret_access_key, region)` | 使用指定镜像与 AWS ECR 的区域和身份。 |
| `builder.from_gcp_registry(image, service_account_json)` | 服务账号可传字典，字符串按本机 JSON 文件路径读取。镜像仓库凭据会出现在导出 JSON 中。 |
| `builder.skip_cache()`、`recipe.skip_cache()` | 在选择来源前调用会同时跳过基础层缓存。在步骤之间调用只影响其后的步骤。 |
| `recipe.copy(src, dest, force_upload=None, user=None, mode=None, resolve_symlinks=None, gzip=None)` | `src` 接受上下文中的相对路径、通配符或路径列表，`dest` 是模板内路径。可强制上传、指定属主和八进制权限。省略 `mode` 或传 `None` 时不指定权限，`mode=0` 提交 `0000`。缺省保留符号链接并压缩上传。 |
| `recipe.copy_items(items)` | 按顺序追加复制。每项含 `src`、`dest`，可含 `forceUpload`、`user`、`mode`、`resolveSymlinks`、`gzip`。`mode` 与 `copy` 含义相同。 |
| `recipe.add_mcp_server(servers)` | 添加一个或多个 MCP 服务器名。可使用装有 `mcp-gateway` 命令的自定义镜像或模板。 |
| `recipe.beta_dev_container_prebuild(devcontainer_directory)`、`recipe.beta_set_dev_container_start(devcontainer_directory)` | 为装有 `devcontainer` 的镜像或模板预构建目录，或设置启动和就绪命令。启动需要 `sudo` 和 `/prepare-exec.sh`，并会写入 `/devcontainer.sh` 和 `/devcontainer.up`。 |

复制符号链接时，`resolve_symlinks=True` 会读取目标内容，包括当前用户有权限读取的上下文外文件。省略或传 `False` 会保留链接本身。选中指向目录的链接时，两种设置都会将目录子项加入归档。悬空链接可保留，要求读取其目标时会在准备上传归档时报文件不存在。

`to_json` 会为 COPY 读取本机文件并计算哈希。SDK 在申请构建前读取本地文件并计算哈希。请在上传完成前保持文件不变。需要上传时，归档内容与缓存查询的哈希不一致会中止本次构建，不会上传变化后的内容。杭州一次 COPY 查询返回缓存已存在，随后服务拒绝了构建步骤并返回 400。已启用的构建步骤和可用基础模板由地域服务决定。

用 `builder = client.Template()` 或 `builder = client.AsyncTemplate()` 开始。下表中每个镜像方法都返回可继续添加步骤的 `TemplateRecipe`。这些方法在本地执行。

| 方法 | 入参 | 默认结果 |
| --- | --- | --- |
| `builder.from_debian_image(variant="stable")` | 可选字符串标签 | `debian:stable` |
| `builder.from_ubuntu_image(variant="latest")` | 可选字符串标签 | `ubuntu:latest` |
| `builder.from_fedora_image(variant="44")` | 可选字符串标签 | `fedora:44` |
| `builder.from_alpine_image(variant="3.24")` | 可选字符串标签 | `alpine:3.24` |
| `builder.from_arch_image(variant="latest")` | 可选字符串标签 | `archlinux:latest` |
| `builder.from_python_image(version="3")` | 可选字符串版本标签 | `python:3` |
| `builder.from_node_image(variant="lts")` | 可选字符串标签 | `node:lts` |
| `builder.from_bun_image(variant="latest")` | 可选字符串标签 | `oven/bun:latest` |
| `builder.from_base_image()` | 无 | `e2bdev/base` 容器镜像 |

以下方法按调用顺序追加 `RUN` 步骤，均返回当前构建对象。`path`、`src` 和 `dest` 接受容器内路径的字符串或 `pathlib.Path`。`packages` 接受单个字符串或字符串列表。`user` 是可选的构建用户。镜像应提供对应命令及访问软件源或仓库所需的网络。

构建配置的 `make_dir(mode=0)` 省略权限选项，`git_clone` 省略为零的 `depth` 和空的分支或路径。要明确指定目录权限 `0000`，可写 `recipe.run_cmd("mkdir -p -m 0000 /app")`。

| 方法 | 入参与默认值 | 构建时执行的操作 |
| --- | --- | --- |
| `recipe.remove` | 必填 `path`，可传路径列表。可选 `force=False`、`recursive=False`、`user=None` | `rm`，分别可启用强制和递归删除。 |
| `recipe.rename` | 必填 `src`、`dest`。可选 `force=False`、`user=None` | `mv`，可覆盖目标。 |
| `recipe.make_dir` | 必填 `path`，可传路径列表。可选整数 `mode=None`、`user=None` | `mkdir -p`，例如 `mode=0o750`。 |
| `recipe.make_symlink` | 必填 `src`、`dest`。可选 `user=None`、`force=False` | `ln -s`，可替换原链接。 |
| `recipe.pip_install` | 可选 `packages=None`、`g=True` | `pip install`。省略包时安装当前目录，`g=False` 使用 `--user`。 |
| `recipe.npm_install` | 可选 `packages=None`、`g=False`、`dev=False` | `npm install`，可启用 `-g` 和 `--save-dev`。 |
| `recipe.bun_install` | 可选 `packages=None`、`g=False`、`dev=False` | `bun install`，可启用 `-g` 和 `--dev`。 |
| `recipe.apt_install` | 必填 `packages`。可选 `no_install_recommends=False`、`fix_missing=False` | 以 root 更新 apt 索引并安装所列软件包。 |
| `recipe.git_clone` | 必填字符串 `url`。可选 `path=None`、`branch=None`、整数 `depth=None`、`user=None` | `git clone`，可指定目录、分支、深度和用户。 |

可在构建前用 `json.loads(client.Template.to_json(recipe))["steps"][-1]["args"]` 检查最后一个步骤。下表是分别从新构建配置执行左列调用时取得的结果。数组的第二项若存在，表示该构建步骤的执行用户。

| Python 调用 | 生成的 `RUN.args` |
| --- | --- |
| `recipe.remove("/tmp/old", force=True)` | `["rm -f /tmp/old"]` |
| `recipe.rename("/old dir", "/app")` | `["mv '/old dir' /app"]` |
| `recipe.make_dir("/app", mode=0o750)` | `["mkdir -p -m 0750 /app"]` |
| `recipe.make_symlink("/opt/bin", "/app/bin")` | `["ln -s /opt/bin /app/bin"]` |
| `recipe.pip_install("click")` | `["pip install click", "root"]` |
| `recipe.npm_install("eslint", dev=True)` | `["npm install --save-dev eslint"]` |
| `recipe.bun_install("typescript", g=True)` | `["bun install -g typescript", "root"]` |
| `recipe.apt_install("git", no_install_recommends=True)` | `["apt-get update && DEBIAN_FRONTEND=noninteractive DEBCONF_NOWARNINGS=yes apt-get install -y --no-install-recommends git", "root"]` |
| `recipe.git_clone("https://example.org/project", depth=1)` | `["git clone https://example.org/project --depth 1"]` |

`client.Template.to_json(template)` 和 `client.Template.to_dockerfile(template)` 分别将本 SDK 的 `TemplateRecipe` 或 `FinalTemplateRecipe` 对象导出为 E2B 构建配置 JSON 字符串和 Dockerfile 字符串。JSON 包含配置过的镜像仓库用户名与密码，只在可信位置保存。Dockerfile 包含镜像、普通构建指令和启动命令。就绪检查、私有仓库认证以及单条 RUN 的执行用户在 JSON 中可见。使用 POP 创建模板时，可以将只含适用镜像和步骤的构建配置交给 `build_config`。指定模板来源、云仓库身份、跳过缓存或本地文件复制时，使用地域 `Template.build` 或 `build_in_background`。

构建配置 JSON 会保留镜像名、`set_user` 指定的用户、工作目录和命令中的空字符串、空白和 NUL。服务决定能否用于构建。

```python
from agent_sandbox_sdk import AgentSandbox

client = AgentSandbox(endpoint="sandbox.cn-hangzhou.aliyuncs.com")
recipe = client.Template().from_python_image("3.12-slim").make_dir("/app").set_workdir("/app")
import json

print(json.loads(client.Template.to_json(recipe))["fromImage"])
print(client.Template.to_dockerfile(recipe), end="")
# 提交模板时使用 client.Template.create("py-service", team_id=team_id, build_config=recipe)
```

运行这段本地示例输出

```text
python:3.12-slim
FROM python:3.12-slim
RUN mkdir -p /app
WORKDIR /app
```

<a id="template-from_image"></a>

#### `Template.from_image`

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `image` | `str` | 必填 | 镜像地址 |
| `username` | `str / None` | 非必填 | 私有仓库用户名，与 `password` 成对提供。两项的空字符串均随构建配置提交。默认 `None` |
| `password` | `str / None` | 非必填 | 镜像仓库密码，保留原文中的空格。默认 `None` |

**出参**　`TemplateRecipe`。可继续添加步骤，也可作为 `build_config` 传给 `Template.create` 创建普通模板或 Layer。

**调用**

```python
recipe = client.Template().from_image("python:3.12-slim")
print(type(recipe).__name__)
```

**实际输出**

```text
TemplateRecipe
```

<a id="templaterecipe-run_cmd"></a>

#### `TemplateRecipe.run_cmd`

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `command` | `str / list[str]` | 必填 | 一条命令或按顺序执行的命令列表 |
| `user` | `str / None` | 非必填 | 执行这一步命令的用户。默认 `None`，只提交命令。显式传入 `"app:staff"` 或 `""` 时，原值作为 `RUN` 步骤的第二个参数提交 |

**出参**　当前 `TemplateRecipe` 对象，可继续添加步骤。

**调用**

```python
recipe = client.Template().from_image("python:3.12-slim")
result = recipe.run_cmd(["python -V", "pwd"], user="app")
print(type(result).__name__)
print(result is recipe)
```

**实际输出**

```text
TemplateRecipe
True
```

<a id="templaterecipe-set_user"></a>

#### `TemplateRecipe.set_user`

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `user` | `str` | 必填 | 用户名、UID 或带组的用户标识，例如 `app:staff` |

**出参**　当前 `TemplateRecipe` 对象，可继续添加步骤。

**调用**

```python
recipe = client.Template().from_image("python:3.12-slim")
result = recipe.set_user("app")
print(type(result).__name__)
print(result is recipe)
```

**实际输出**

```text
TemplateRecipe
True
```

<a id="templaterecipe-set_workdir"></a>

#### `TemplateRecipe.set_workdir`

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `workdir` | `str / Path` | 必填 | 模板中的工作目录 |

**出参**　当前 `TemplateRecipe` 对象，可继续添加步骤。

**调用**

```python
recipe = client.Template().from_image("python:3.12-slim")
result = recipe.set_workdir(Path("/opt/app"))
print(type(result).__name__)
print(result is recipe)
```

**实际输出**

```text
TemplateRecipe
True
```

<a id="templaterecipe-set_envs"></a>

#### `TemplateRecipe.set_envs`

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `envs` | `dict[str, str]` | 必填 | 键为环境变量名，例如 `LANG`。构建配置 JSON 保留空字符串和多行值。导出 Dockerfile 时，键和值不能含换行或 NUL。 |

**出参**　当前 `TemplateRecipe` 对象，可继续添加步骤。

**调用**

```python
recipe = client.Template().from_image("python:3.12-slim")
result = recipe.set_envs({"LANG": "C", "MODE": "test"})
print(type(result).__name__)
print(result is recipe)
```

**实际输出**

```text
TemplateRecipe
True
```

<a id="templaterecipe-set_start_cmd"></a>

#### `TemplateRecipe.set_start_cmd`

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `start_cmd` | `str` | 必填 | 实例启动命令 |
| `ready_cmd` | `str / ReadyCmd` | 必填 | 就绪检查命令 |

**出参**　`FinalTemplateRecipe`，包含给定的启动命令和就绪检查命令。创建普通模板或 Layer 时使用 `client.Template.create(..., build_config=result)`。

**调用**

```python
recipe = client.Template().from_image("python:3.12-slim")
result = recipe.set_start_cmd("python -m http.server 8000", "curl -fsS http://localhost:8000/")
print(type(result).__name__)
print(result is recipe)
```

**实际输出**

```text
FinalTemplateRecipe
False
```

<a id="templaterecipe-set_ready_cmd"></a>

#### `TemplateRecipe.set_ready_cmd`

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `ready_cmd` | `str / ReadyCmd` | 必填 | 就绪检查命令 |

**出参**　`FinalTemplateRecipe`，包含给定的就绪检查命令。创建普通模板或 Layer 时使用 `client.Template.create(..., build_config=result)`。

**调用**

```python
recipe = client.Template().from_image("python:3.12-slim")
result = recipe.set_ready_cmd("test -s /tmp/ready")
print(type(result).__name__)
print(result is recipe)
```

**实际输出**

```text
FinalTemplateRecipe
False
```

## 打印模板构建日志


`default_build_logger(min_level=None)` 返回本机回调，默认显示 `info` 及以上级别。未识别的级别按 `info` 展示，并在消息中保留原级别。自定义回调可直接读取原级别。级别从低到高依次为 `debug`、`info`、`warn`、`error`。每条普通日志提供时间、级别和消息，调用回调后显示在标准输出。

```python
from datetime import datetime, timezone
from agent_sandbox_sdk import LogEntry, default_build_logger

log = default_build_logger(min_level="warn")
log(LogEntry(timestamp=datetime.now(timezone.utc), level="warn", message="重试镜像拉取"))
```

要获取地域服务返回的日志，调用 `client.Template.get_build_status(template_id, build_id, team_id=team_id)`。结果的 `logs` 是文本行，`log_entries` 保留结构化记录。将其中的 `timestamp` 解析成 `datetime`，连同 `level`、`message` 传给 `LogEntry` 即可逐条显示。[查询构建状态](#templateget_build_status)

## 用同一个模板启动不同规格的实例

创建普通模板时，提供 `team_id` 和非空名称，并填写完整规格，例如 1 核、2048 MB。SDK 以这组规格为默认档，按下方清单创建其他档位。每次调用 `Sandbox.create` 只启动一台实例。

默认档使用正整数核和正整数 MB。默认规格含小数核、零值或负值，或者无法用原有默认档格式精确表示时，SDK 以你填写的名称和规格只提交一个模板。

附加档的 CPU 可以填小数，例如 `0.5`。每档的 CPU 和内存都原样提交。服务决定是否接受以及能否完成构建。拿到模板 ID 后，启动前请查询该档的构建状态。

### 自定义规格

要用自己的清单替换内置三档，在运行创建模板的程序前设置这个环境变量。

```sh
export AGENT_SANDBOX_TEMPLATE_PROFILES='[{"cpu":4,"memory_size":12288}]'
```

变量值是 JSON 数组，每项填写 `cpu`（数值，单位核）和 `memory_size`（有符号 32 位整数，单位 MB）。下面的示例用 1 核、2048 MB 创建模板，最终只有 1 核、2048 MB（默认）和 4 核、12288 MB 两档。设为 `[]` 只创建填写的默认档。未设置或空字符串时使用内置三档。更改变量只影响以后创建的模板。

### 创建模板

配置阿里云 RAM 凭据，把 `SANDBOX_TEAM_ID` 设为目标 Team 的 ID，`SANDBOX_TEMPLATE_IMAGE` 设为该地域可拉取的 Linux 镜像。[凭据配置](configuration.md)

```python
import os
from agent_sandbox_sdk import AgentSandbox

client = AgentSandbox(endpoint="sandbox.cn-hangzhou.aliyuncs.com")
team_id = os.environ["SANDBOX_TEAM_ID"]

result = client.Template.create(
    name="reports", team_id=team_id,
    build_config={"image": os.environ["SANDBOX_TEMPLATE_IMAGE"]},
    runtime_config={"cpu": 1, "memory_size": 2048},
)
template_id = result.template.template_id
for p in result.template.profiles:
    print(p.cpu, p.memory_size, p.template_id)
```

`result.template.template_id` 是默认档的 ID。`profiles` 中每项的 `template_id` 属于该项 CPU 和内存对应的规格。创建成功时各档都有 ID，构建状态要另用 `Template.get_info` 查询。

同一 Team 中已有同名模板时，再用这个名称创建多规格模板会报错。名称检查与各档创建是分别提交的请求，并发调用仍可能发生重名冲突，以服务回执为准。要用原名称更换规格，先按现有模板 ID 删除，确认删除成功后再创建。新模板会获得新的 ID。

未配置自定义规格时，本例会创建四档。默认档为 1 核、2048 MB，内置三档为 2 核、4096 MB，4 核、8192 MB 和 8 核、16384 MB。相同规格只创建一次。如果去重后一共有 10 档，SDK 先创建默认档，取得它的真实 ID 后并发提交其余 9 档。若另外配置 10 个不同的附加档，SDK 就在同一次调用中提交全部 10 个附加请求。每档各占一个云模板配额，分别构建。

使用上面的自定义清单时，控制台显示 `abx_reports_1_2048_d`（默认档）和 `abx_reports_4_12288`。SDK 为每档添加两个资源标签。`abx-profile-set` 标识同一次创建的模板，`abx-profile-sizes` 记录规格，例如 `1x2048.4x12288`。服务按各档的完整云模板名和全部标签校验名称、标签数量及长度。

请保留这两个标签。删除或改写 `abx-profile-set` 后，SDK 可能将该档识别为普通模板，更新和删除也只会影响该档。若保留了组标记但规格标签缺失或与实际规格不符，列表和 `Template.get_info` 仍可读取物理模板，规格选择及写入会报错。此时请用创建回执中的各档 ID 在控制台核对模板和标签。省略规格并按名称创建实例时，无法确认所属规格的记录不会用于改写名称；原名称交给实例服务处理。

杭州实际返回的规格和 ID 如下。示例用 `<T1>`、`<T2>` 代替本次创建的模板 ID。

```pycon
>>> [(p.cpu, p.memory_size, p.template_id) for p in result.template.profiles]
[(1, 2048, '<T1>'), (4, 12288, '<T2>')]
```

### 选择规格

等 4 核、12288 MB 档的构建状态为 `ready` 后，传默认档的 `template_id` 和所需规格。SDK 会查到这档的真实 ID，用它启动实例。

```python
sb = client.Sandbox.create(team_id=team_id, template_id=template_id, cpu=4, memory_size=12288)
try:
    print(sb.result.sandbox.template_id)  # 默认档的模板 ID
    print(sb.commands.run("echo ready").stdout, end="")
finally:
    sb.kill()
```

| 输入 | 结果 |
| --- | --- |
| 省略 `cpu` 和 `memory_size` | 传物理模板 ID 时直接启动该档。按受管公开名称启动时使用经云端核实的默认档 |
| 两项都传 | 按 ID 或名称查询云模板。单规格和多规格都按 CPU 和内存精确匹配，包括服务返回的小数核。用匹配的真实模板 ID 启动实例。没有匹配档时抛出 `ValueError`，不创建实例 |
| 只传一项 | 立即抛出 `ValueError`，不会查询模板或创建实例 |
| 按快照 ID 恢复传 `snapshot_id`，按快照名恢复传 `snapshot_name` | 两种方式均沿用快照原规格。指定 CPU 或内存会抛出 `ValueError` |

SDK 核对传入 ID 对应的档、默认档和所选档。默认档或所选档暂时不可见时抛出 `TemplateOperationError`。其他档暂时缺失、构建失败或规格发生变化时，仍可启动已核实的目标档。若同一真实 ID 出现在不同规格且涉及目标档，SDK 会在创建实例前报错。

按 `template_id` 启动且省略规格时，SDK 直接使用传入的 ID，无须模板读取权限。如果传的是实例服务支持的别名，也会使用原值创建。指定规格时需要查到云模板，POP 查询返回的 `TemplateNotFound` 等错误会直接返回。

按 `template_name` 启动且省略规格时，未携带 `idempotency_key` 的调用会先按原名向实例服务发送 `templateName`；若成功或返回非 404 错误则直接返回。仅当实例服务返回 HTTP 404 时，SDK 才在 Team 内查找受管多规格默认档并用默认档真实 ID 启动；没有匹配、仅配置 Team Key、无法取得 RAM 凭据或查询返回 400/401/403 时，原样抛出首次 404 错误。携带 `idempotency_key` 且配置了 RAM 凭据时，SDK 会前置单次查询受管多规格默认档，命中发默认档真实 ID、未命中发 `templateName`，保证同一个幂等键只发送一次创建写请求。按名称指定规格时需要模板读取权限。

`sb.sandbox_id` 是新实例 ID。核实受管模板并选档后，`sb.result.sandbox.template_id` 返回默认档的 ID。省略规格按物理 ID 直接启动时，这个字段取自实例服务，可能是云模板名，也可能缺省（`UNSET`）。按实例 ID 重连使用 `Sandbox.connect`。调用方自行提供的实例 `metadata` 原样保留。

### 查询、更新和删除模板

| 操作 | 用法 |
| --- | --- |
| 查询各档 | `client.Template.get_info(template_id, team_id=team_id).template.profiles`。可传该模板任一档的 ID。返回的 `template.template_id` 是创建时填写的默认档 ID；`profiles[i].template_id` 是第 i 档自己的 ID。某档构建状态为 `error` 时，查询仍成功返回该状态；创建时声明的某档查不到时，查询抛出 `TemplateOperationError` |
| 列出模板 | `pages = client.Template.list(team_id=team_id)`，用 `pages.next_items()` 读一页。多规格模板按默认档显示一行。`prefix` 按公开名称的前缀匹配，区分大小写。省略或传空字符串时保留符合其他筛选条件的所有模板。带用户标签筛选时，各档都须可见并匹配。`max_results` 限制服务每页读取的模板数。合并后，三页可能分别有 10、5、8 个模板，也可能出现空页。`pages.has_next` 为 `True` 时继续读取 |
| 更新配置 | `client.Template.update(template_id, team_id=team_id, build_config={"image": image})` 更新各档的镜像。按规格清单创建的模板保留各档原有的 CPU 和内存，包括用 `[]` 创建的默认档。普通单规格模板可以修改 CPU 和内存 |
| 筛选实例 | `pages = client.Sandbox.list(team_id=team_id, template_id=template_id)` 可传多规格模板任一档的 ID。按多规格聚合时只列出从各档直接启动的实例，排除快照恢复的实例。缺少某档的 ID 时，取页抛出 `TemplateOperationError`。按普通或历史模板 ID 查询，或同时传 `template_id` 和 `template_name` 时，按物理模板查询，保留服务返回的全部实例。`pages.next_items()` 返回空页时，若 `pages.has_next` 为 `True` 则继续读取 |
| 删除模板 | `client.Template.delete(template_id, team_id=team_id)`。单规格只删传入的 ID。多规格可传其中任一档的 ID，SDK 删除同一次创建的各档，默认档最后删。传入的 ID 不存在或无权读取时，直接抛出查询错误 |

例如，`prefix="rep"` 可以匹配公开名称 `reports`，`"Rep"` 不匹配。SDK 先按 `rep` 查询普通云模板，再按 `abx_rep` 查询受管云模板并还原公开名称。阶段切换时也可能返回空页。手动翻页须沿用同一个前缀和其他筛选条件。

要查看各档的构建状态，传入创建时返回的 ID。

```python
from agent_sandbox_sdk import UNSET

info = client.Template.get_info(template_id, team_id=team_id).template
if info.profiles is not UNSET:
    for p in info.profiles:
        if p.status is not UNSET:
            print(p.template_id, p.cpu, p.memory_size, p.status.state)
```

异步方法使用 `client.AsyncTemplate`、`client.AsyncSandbox`。分页用 `await pages.next_items()`。仓库中的完整示例创建模板、等待所选规格就绪、启动实例、执行命令并清理资源。[可运行示例](../examples/template_profiles.py)

### 调用和实际返回

以下是在杭州使用内置规格时，同一次调用过程的返回字段。示例用 `<T1>` 至 `<T4>` 代替模板 ID，`<S1>` 代替实例 ID。`image` 是可拉取的 Linux 镜像，`tags` 是本次创建时设置的资源标签。

| Python 调用 | 读取的字段和实际值 |
| --- | --- |
| `r = client.Template.create("reports", team_id=team_id, build_config={"image": image}, runtime_config={"cpu": 1, "memory_size": 2048}, resource_tags=tags)` | `r.template.template_id` → `'<T1>'`。 `[(p.cpu, p.memory_size, p.template_id) for p in r.template.profiles]` → `[(1, 2048, '<T1>'), (2, 4096, '<T2>'), (4, 8192, '<T3>'), (8, 16384, '<T4>')]` |
| `t = client.Template.get_info("<T1>", team_id=team_id).template` | `[(p.template_id, p.status.state) for p in t.profiles]` → `[('<T1>', 'ready'), ('<T2>', 'ready'), ('<T3>', 'ready'), ('<T4>', 'ready')]` |
| `items = client.Template.list(team_id=team_id, resource_tags=tags, max_results=1).next_items()` | `[t.template_id for t in items]` → `['<T1>']` |
| `sb = client.Sandbox.create(team_id=team_id, template_id="<T1>", cpu=4, memory_size=8192)` | `(sb.sandbox_id, sb.result.sandbox.template_id)` → `('<S1>', '<T1>')`。重连该实例后调用 `out = connected.commands.run("printf ready")`，`(out.stdout, out.exit_code)` → `('ready', 0)` |
| `items = client.Sandbox.list(team_id=team_id, template_id="<T3>", state=["running"], max_results=10).next_items()` | `[(s.sandbox_id, s.template_id, s.state) for s in items]` → `[('<S1>', '<T1>', 'running')]` |
| `r = client.Template.update("<T3>", team_id=team_id, runtime_config={"allow_internet_access": False})` | `(r.template.template_id, r.code)` → `('<T1>', '200')`。四个原 ID 查得的出网设置均为 `False` |
| `r = client.Template.delete("<T1>", team_id=team_id)` | `(r.code, bool(r.request_id))` → `('200', True)`。按四个原 ID 分别查询均返回 404 |

代码中的 `"reports"` 代替本次创建的临时名称，表中仅列与选档有关的调用参数。删除模板前，本例已用 `sb.kill()` 释放实例。

### 失败后怎么处理

任一档的创建、更新或删除请求失败，整次调用就失败。服务直接拒绝默认档创建时，SDK 返回该服务错误。创建请求已提交却缺少有效回执，或多档写入未完成时，应用会收到一个 `TemplateOperationError`。已受理的写入可能继续生效。

创建返回 ID 后，各档分别构建。用 `client.Template.get_info(...).template.profiles` 读取每档状态。所有档都是 `ready` 才表示整组就绪。首次构建中为 `building`，更新中为 `updating`。如果某档首次构建失败（`error`）或更新失败（`updateFailed`），可从详情读取该状态及服务返回的 `p.status.reason`。

部分创建失败后，SDK 尝试删除本次获得真实 ID 的档。还有其他档的结果未知或清理失败时保留默认档。更新失败会停止后续提交，已受理的修改保留。删除失败也会停止，已删除的档保持已删除。如果最后删除默认档时丢失回执，需另行核对默认档。异步调用在提交写请求后收到取消时，可通过底层原因识别 `asyncio.CancelledError`。

需要核对时，可从捕获的 `TemplateOperationError` 读取以下字段。

成功后可遍历 `result.api_metadata.template_writes`。每条回执含操作名 `action`、云模板 ID `template_id`、请求 ID `request_id` 和 HTTP 状态 `status_code`。部分失败时从 `exc.template_writes` 读取同一组字段。

| 字段 | 可以核对什么 |
| --- | --- |
| `exc.template_id`、`exc.failed_template_id` | 已知的默认档 ID，以及出错请求已知的目标 ID。尚未取得的值为 `None` |
| `exc.remaining_template_ids`、`exc.missing_sizes` | 已取得且本次更新或删除尚未确认成功的真实 ID，以及缺少 ID 的规格。列表缺项可能是暂时不可见 |
| `exc.creation_marker` | 创建结果不明且没拿到 ID 时的本次创建标记 |
| `exc.request_ids`、`exc.causes` | 服务实际给出的相关请求 ID 和底层错误，包含清理错误。第一个底层错误通常也可通过 `exc.__cause__` 取得 |

按创建回执或错误中的原 ID，在同一地域和 Team 的控制台或原生 POP `GetTemplate` 查询每个云模板。缺档时，SDK 的 `Template.get_info` 会返回整体失败。若缺少创建 ID 但取得了 `creation_marker`，用原生 `ListTemplates` 按标签 `abx-profile-set` 找到本次创建的候选，再核对云名和规格。列表暂未查到时稍后再查。如需单独清理已核实归属的残留档，请使用控制台或原生 POP。[控制台管理云模板](https://help.aliyun.com/zh/agent-sandbox/console-management-custom-templates)

模板写入请求只发送一次。未指定 `retries` 时，模板详情和模板列表，遇到 HTTP 429、502、503、504 或临时网络错误后最多尝试三次。第二、三次尝试前分别至少等待 1 秒和 2 秒，并遵守服务的 `Retry-After` 和调用期限。区域 POP 的实例列表查询或显式指定 `retries` 时，使用[客户端的限流重试设置](client-options.md#设置客户端默认值和单次覆盖)。

### RAM 权限

下表中的模板和 Key 管理操作的 RAM 资源范围均为 `"*"`，请求中填写目标 `team_id`。启动实例还需要所属 Team 的 API Key，可显式传入，也可用 RAM 凭据查询唯一有效且可读取完整值的既有 Key。[Sandbox API 授权元数据](https://api.aliyun.com/meta/v1/products/Sandbox/versions/2026-08-20/api-docs.json)

| 功能 | RAM Action |
| --- | --- |
| 创建多规格模板 | `sandbox:ListTemplates`、`sandbox:CreateTemplate` |
| 创建部分失败后清理已确认创建的档 | `sandbox:DeleteTemplate` |
| 列出模板、按共同标签筛选 | `sandbox:ListTemplates` |
| 按公开名称识别受管模板或选择规格 | `sandbox:ListTemplates`。指定规格且列表缺少 CPU 或内存时，还需 `sandbox:GetTemplate` |
| 按 ID 查询或选规格，模板只有一档（含用 `[]` 创建的默认档） | `sandbox:GetTemplate` |
| 用默认档 ID 并指定默认规格启动 | `sandbox:GetTemplate` |
| 传真实模板 ID 或实例网关可直接识别的 `template_name`，省略规格直接启动 | 使用所属 Team 的 API Key，无须模板读取权限 |
| 两档及以上，按 ID 查询所有档、从非默认档 ID 选档或从默认档 ID 启动另一档 | `sandbox:GetTemplate`、`sandbox:ListTemplates` |
| 按 ID 更新或删除整个模板 | `sandbox:GetTemplate`，以及 `sandbox:UpdateTemplate` 或 `sandbox:DeleteTemplate`。两档及以上还需 `sandbox:ListTemplates` |
| 按实例 ID 查询、重连、更新、暂停或终止 | 使用所属 Team 的 API Key，无须模板权限 |
| 通过 RAM 查找既有 Team API Key | `sandbox:ListApiKeys`、`sandbox:DescribeApiKey` |

按多规格模板筛选实例时，确认成员需要 `sandbox:GetTemplate`，按公开名查找或有多个档位时还需 `sandbox:ListTemplates`。读取实例列表使用 RAM 签名的区域 POP，不能与非空 `metadata` 同时筛选。具体要求见[查询实例所需的凭据](configuration.md#配置-team-api-key)和[实例列表权限](configuration.md#配置-ram-凭据)。

已配置 Team Key、仅需选档启动时，RAM 管理员可在「权限管理 → 权限策略」创建下列自定义策略，再授予实际运行应用的 RAM 用户或角色。

```json
{
  "Version": "1",
  "Statement": [{
    "Effect": "Allow",
    "Action": ["sandbox:GetTemplate", "sandbox:ListTemplates"],
    "Resource": "*"
  }]
}
```
