"""Render the target control reference from the shipped contract and Python resource declarations."""

from __future__ import annotations

import argparse
import ast
import json
from pathlib import Path
import re

from render_request_parameters import resolve
from generate_control_sdk import ModelWriter, PROJECTIONS, pascal, response_definitions


ROOT = Path(__file__).resolve().parents[1]
SPEC = ROOT / "specs/control-2026-12-15.json"
RESOURCES = ROOT / "src/agent_sandbox_sdk/_resources.py"

CUSTOM_DOMAIN_INTRO = '这五个方法通过所选地域的 Sandbox/2026-08-20 接口管理域名，使用客户端配置的 RAM 身份。以下 Python 示例使用新加坡（`ap-southeast-1`），域名、描述、证书名称和请求 ID 均已脱敏。异步调用使用 `client.AsyncCustomDomain` 并等待各方法的结果。异步列表先调用 `list()` 取得分页器，再用 `await pages.next_items()` 取页。'

# Keyword expressions in these examples refer to the user's actual resource IDs and configuration.
EXAMPLES = {
    "CreateCustomDomain": """
    domain_name=domain_name,
    description=description,
    cert_config={
        "cert_name": description,
        "certificate": Path("fullchain.pem").read_text(encoding="ascii"),
        "private_key": Path("private-key.pem").read_text(encoding="ascii"),
    },
""",
    "ListCustomDomains": 'page_number=1, page_size=20',
    "GetCustomDomain": 'domain_name=domain_name',
    "UpdateCustomDomain": """
    domain_name=domain_name,
    description="sandbox-entry-updated",
""",
    "DeleteCustomDomain": 'domain_name=domain_name',
    "ChangeResourceGroup": 'resource_type="Team", resource_id=team_id, new_resource_group_id=group_id',
    "GetMetricData": 'team_id=team_id, metric_names=["cpuUsedCores"], period=60',
    "GetResourceUsage": 'team_id=team_id, usage_names=["activeVCPU"], start_time=start_time, end_time=end_time, granularity="Hour"',
    "CreateTeam": 'name="reports", description="Report jobs"',
    "ListTeams": "max_results=20",
    "GetTeam": "team_id=team_id",
    "UpdateTeam": 'team_id=team_id, description="Daily report jobs"',
    "DeleteTeam": "team_id=team_id",
    "CreateApiKey": 'team_id=team_id, name="reports-reader"',
    "ListApiKeys": "team_id=team_id, max_results=20",
    "DescribeApiKey": "team_id=team_id, api_key_id=api_key_id",
    "UpdateApiKey": 'team_id=team_id, api_key_id=api_key_id, status="inactive"',
    "ResetApiKey": "team_id=team_id, api_key_id=api_key_id",
    "DeleteApiKey": "team_id=team_id, api_key_id=api_key_id",
    "ListQuota": "max_results=20",
    "GetTeamQuota": "team_id=team_id",
    "UpdateTeamQuota": "team_id=team_id, cpu=cpu_limit, memory_size=memory_limit_mb",
    "DeleteTeamQuota": "team_id=team_id",
    "CreateSandbox": "team_id=team_id, template_id=template_id, timeout=300",
    "ListSandboxes": 'team_id=team_id, state=["running"], max_results=20',
    "GetSandbox": "team_id=team_id, sandbox_id=sandbox_id",
    "UpdateSandbox": "team_id=team_id, sandbox_id=sandbox_id, timeout=420",
    "PauseSandbox": "team_id=team_id, sandbox_id=sandbox_id, memory=True",
    "ConnectSandbox": "team_id=team_id, sandbox_id=sandbox_id, timeout=300",
    "DeleteSandbox": "team_id=team_id, sandbox_id=sandbox_id",
    "AllocateSandboxL4Endpoint": "team_id=team_id, sandbox_id=sandbox_id, internal_port=8080",
    "CreateTemplate": 'team_id=team_id, name="reports", build_config={"image": image}',
    "ListTemplates": 'team_id=team_id, prefix="rep", max_results=20',
    "GetTemplate": "team_id=team_id, template_id=template_id",
    "UpdateTemplate": 'team_id=team_id, template_id=template_id, qos="default"',
    "DeleteTemplate": "team_id=team_id, template_id=template_id",
    "CreateSnapshot": 'team_id=team_id, sandbox_id=sandbox_id, name="reports-before-update"',
    "ListSnapshots": "team_id=team_id, max_results=20",
    "GetSnapshot": "team_id=team_id, snapshot_id=snapshot_id",
    "DeleteSnapshot": "team_id=team_id, snapshot_id=snapshot_id",
    "CreateVolume": 'team_id=team_id, name="reports", oss_volume_config=oss_volume_config, role=role_arn',
    "ListVolumes": "team_id=team_id, max_results=20",
    "GetVolume": "team_id=team_id, volume_id=volume_id",
    "UpdateVolume": "team_id=team_id, volume_id=volume_id, role=role_arn",
    "DeleteVolume": "team_id=team_id, volume_id=volume_id",
}
# Select useful public fields rather than printing secrets or interpreter-dependent object addresses.
REGIONAL_OBSERVATIONS = {
    "CreateCustomDomain": """```text
api.sandbox.example.com sandbox-entry
200 <请求 ID>
```

创建回执中的域名是控制域名。如需自定义 TLS，请在 `tls_config` 中填写该地域支持的 TLS 协议版本和加密套件组合。""",
    "ListCustomDomains": """```text
['api.sandbox.example.com']
200 <请求 ID>
```

在杭州读取空列表时，同步和异步调用的第一页均返回 HTTP 200、0 个域名和非空请求 ID。""",
    "GetCustomDomain": """```text
api.sandbox.example.com sandbox-entry
200 <请求 ID>
```

新加坡可用 `*.sandbox.example.com` 或创建回执中的 `api.sandbox.example.com` 查询同一条绑定。对裸域名 `sandbox.example.com` 的查询返回 HTTP 404（`NotFound`）。在杭州查询未注册的域名，同步和异步调用也都收到 `CloudApiError`，可读取 `error.status_code`、`error.code` 和 `error.request_id`。""",
    "UpdateCustomDomain": """```text
api.sandbox.example.com sandbox-entry-updated
200 <请求 ID>
```

再次调用 `get_info` 可读到新描述。""",
    "DeleteCustomDomain": """```text
200 <请求 ID>
```

删除后再次调用 `get_info` 返回 HTTP 404（`NotFound`），列表中也查不到原绑定。""",
    "GetMetricData": "在杭州按一个 Team 查询 `cpuUsedCores`、设置 60 秒周期时，同步和异步调用均返回 HTTP 200，包含 1 个指标结果，请求 ID 有值。",
    "GetResourceUsage": "在杭州按一个 Team 查询最近两个已结束的 UTC 整点小时，指定 `activeVCPU` 和 `Hour` 时，同步和异步调用均返回 HTTP 200。该时段有 0 个用量分组，请求 ID 有值。",
}

DOMAIN_OUTPUT = {
    "cert_config": "域名使用的 HTTPS 证书配置",
    "description": "自定义域名的描述",
    "created_at": "域名的创建时间，Unix 时间戳，单位为毫秒",
    "updated_at": "域名的最后更新时间，Unix 时间戳，单位为毫秒",
}
REGIONAL_OUTPUT = {
    "RegionalResourceUsageInfo": {
        "start_time": "请求区间的起点，包含该时刻",
        "end_time": "请求区间的终点，不包含该时刻",
    },
    "RegionalResourceUsageInfoGroupsItem": {
        "dimensions": "本组用量对应的 Team、模板、快照或沙箱版本",
    },
    "RegionalResourceUsageInfoGroupsItemItemsItem": {
        "unit": "用量单位。CPU 为 CoreSecond（核秒），内存和磁盘为 GiBSecond（GiB 秒）",
        "total": "整个查询区间的累计用量，可省略。零表示累计用量为零",
    },
    "RegionalResourceUsageInfoGroupsItemItemsItemBucketsItem": {
        "start_time": "这段用量统计的开始时间，包含此时刻",
        "end_time": "这段用量统计的结束时间，区间不含此时刻",
    },
    "RegionalMetricDataInfo": {
        "start_time": "时序查询的开始时间，包含此时刻",
        "end_time": "时序查询的结束时间，区间不含此时刻",
    },
    "CustomDomainPage": {
        "total": "匹配查询的域名总数",
    },
}

READ = {
    "CustomDomain": "result.domain_name, result.description", "ResourceGroup": "result.request_id",
    "Metrics": "len(result.metric_data.results)", "ResourceUsage": "len(result.resource_usage.groups)",
    "ApiKey": "result.api_key.api_key_id",
    "Sandbox": "result.sandbox_id, result.state",
    "Snapshot": "result.snapshot.snapshot_id", "Team": "result.team.team_id, result.team.name",
    "Template": "result.template.template_id",
    "Volume": "result.volume.volume_id",
    "Quota": "result.quota.cpu",
}
ROW = {
    "CustomDomain": "domain_name",
    "ApiKey": "api_key_id", "Snapshot": "snapshot_id",
    "Team": "name", "Template": "template_id",
    "Volume": "volume_id", "Quota": "tag_value", "Sandbox": "sandbox_id",
}

# The shipped specification retains types and constraints. Explanations below use
# the names a Python caller sees. Context-specific meanings are resolved separately.
OUTPUT_MEANING = {
    "custom_domains": '自定义域名。',
    "domain_name": '自定义域名。',
    "cert_config": '域名使用的 HTTPS 证书配置。',
    "cert_name": '证书名称，用于在控制台标识该证书。',
    "certificate": 'PEM 格式的证书公钥内容，包含完整的证书链。',
    "private_key": '服务端加密保存的证书私钥，查询时不返回明文。',
    "tls_config": '域名使用的 TLS 协议配置。',
    "max_version": '允许的最高 TLS 协议版本。取值示例：TLSv1.2、TLSv1.3。不配置时使用服务端默认值，不要传入空字符串。',
    "min_version": '允许的最低 TLS 协议版本。取值示例：TLSv1.2、TLSv1.3。不配置时使用服务端默认值，不要传入空字符串。',
    "cipher_suites": '允许使用的 TLS 加密套件列表。省略整个 TLS 配置时使用平台默认设置。',
    "has_more": '是否有下一页',
    "next_offset": '下一页偏移量',
    "metric_data": '各指标的查询结果。以 QuotaRatio 结尾的指标返回 0～100 的百分数（Percent），例如 25 表示 25%。',
    "period": '本次查询使用的数据点间隔，单位为秒。',
    "time": '查询的时刻。仅单点查询返回。',
    "start_time": '时序查询的开始时间，包含此时刻。',
    "end_time": '时序查询的结束时间，区间不含此时刻。',
    "group_by": '本次查询使用的分组键。不分组时为空数组。',
    "results": '每个请求指标对应一条结果。',
    "metric_name": '对应请求中的指标名称。',
    "unit": '指标值的单位，例如 Core 表示 CPU 核。',
    "series": '该指标的各条时间序列。没有数据点时返回空数组。',
    "dimensions": '这条序列对应的 Team、模板或其他分组值。',
    "points": '按时间先后排列的数据点，只列出有指标值的时刻。',
    "timestamp": '指标值对应的时间，使用 UTC 整秒时间。',
    "value": '该时刻的指标值，单位见 unit。',
    "resource_usage": '查询区间及各组的用量结果。',
    "granularity": '本次查询使用的汇总粒度，取值为 All、Hour 或 Day。',
    "groups": '各分组的用量。不分组时汇总整个查询范围。没有匹配分组时返回空数组。',
    "items": '每个请求用量项在本组中的查询结果。',
    "usage_name": '请求中指定的用量项名称。',
    "buckets": '按时间顺序返回有用量数据的小时或日分段。无可用分段时返回空数组。granularity 为 All 时省略。',
    "quantity": '这段时间内的累计用量，单位见 unit。',
    "page_number": '本次返回的数字页号。',
    "page_size": '本次返回的数字页长。',
    "success": '服务返回的操作结果。',
    "http_status_code": '服务正文记录的 HTTP 状态码。',
    "path": "挂载在实例内的目录",
    "account_id": "云账号 ID",
    "alias": "模板别名",
    "client_id": "客户端 ID",
    "disk_size_mb": "实例网关的原始 `diskSizeMB` 值。分配的规格请读 `disk_size`",
    "envd_access_token": "访问实例 envd 的令牌",
    "envd_version": "实例服务的 envd 版本",
    "last_modified_time": "最后修改时间",
    "plan": "套餐",
    "rules": "按目标分组的网络规则",
    "sandbox_idle_timeout_in_seconds": "实例空闲超时（秒）",
    "secure": "实例是否启用安全模式",
    "team_plan": "所属 Team 的套餐",
    "total_count": "匹配记录总数",
    "volume_mounts": "服务返回的卷挂载列表",
    "code": "结果码", "message": "结果说明", "request_id": "请求 ID",
    "next_token": "下一页游标", "max_results": "每页最多返回的记录数", "total": "记录总数",
    "team": "团队信息", "teams": "本页团队", "api_key": "API Key 信息", "api_keys": "本页 API Key",
    "quota": "配置的配额", "quotas": "本页配额", "usage": "当前已使用的配额",
    "sandbox": "实例连接信息", "sandboxes": "本页实例", "template": "模板信息", "templates": "本页模板",
    "snapshot": "快照信息", "snapshots": "本页快照", "volume": "存储卷", "volumes": "本页存储卷",
    "name": "名称", "description": "描述", "state": "状态", "status": "当前状态", "status_reason": "状态原因",
    "user_id": "用户 ID", "username": "用户名", "team_id": "团队 ID", "team_name": "团队名称",
    "resource_group_id": "资源组 ID", "allow_update_team_name": "是否允许修改团队名称",
    "qos": "套餐", "team_qos": "所属团队的套餐", "read_only": "是否只读", "source": "来源",
    "api_key_id": "API Key ID", "api_key_value": "密钥明文", "api_key_mask": "脱敏密钥",
    "ip_whitelist": "允许使用此密钥的来源 IP 列表", "ip_blacklist": "禁止使用此密钥的来源 IP 列表",
    "ip_address": "IP 地址或 CIDR 网段", "allowed_vpcs": "允许的来源 VPC ID",
    "created_at": "创建时间", "created_time": "创建时间", "updated_at": "更新时间", "started_at": "启动时间",
    "expire_time": "到期时间", "expired_time": "到期时间", "last_used_time": "最近一次使用时间", "end_at": "预计到期时间",
    "cpu": "CPU 核数（vCPU）", "memory_size": "内存容量（MB）", "disk_size": "磁盘容量（MB）",
    "instance_count": "实例数", "scaling_cpu_per_minute": "每分钟扩容的 vCPU 配额",
    "create_snapshot_concurrency": "创建快照的并发数", "pause_concurrency": "暂停实例的并发数",
    "resume_concurrency": "恢复实例的并发数", "create_sandbox_concurrency": "从快照创建实例的并发数",
    "sandbox_id": "实例 ID", "template_id": "模板 ID", "template_name": "模板名称", "snapshot_id": "快照 ID",
    "pause_mode": "暂停完成后保存的内容。full 包括内存和文件系统，filesystem 仅包括文件系统", "on_timeout": "到期时执行的操作",
    "timeout": "总时长（秒）", "auto_resume": "流量能否自动恢复完整暂停的实例",
    "idle_timeout": "显式设置的空闲超时（秒）", "paused_retention": "暂停后的保留时长（秒）",
    "domain": "实例流量入口的基础域名", "access_token": "实例内命令、文件和终端的访问令牌",
    "traffic_access_token": "受保护业务端口的访问令牌", "metadata": "自定义元数据",
    "network": "实例网络设置", "allow_public_traffic": "是否允许匿名访问公网业务端口",
    "mask_request_host": "转发请求使用的 Host 模板", "allow_internet_access": "是否允许访问公网",
    "allow_out": "允许出站访问的目标", "deny_out": "禁止出站访问的目标",
    "resource_tags": "资源标签", "tag_key": "标签键", "tag_value": "标签值",
    "host": "端点主机名", "port": "访问端口", "internal_port": "实例内端口", "protocol": "连接协议",
    "runtime_config": "运行配置", "build_config": "构建配置", "egress_vpc_config": "出站 VPC 配置",
    "network_config": "构建网络配置", "vpc_config": "VPC 网络配置", "vpc_id": "VPC ID",
    "security_group_id": "安全组 ID", "v_switch_id": "交换机 ID", "v_switch_ids": "交换机 ID 列表", "role": "访问角色",
    "log_config": "日志配置", "project": "日志项目名", "logstore": "日志库名", "image": "镜像地址", "os_type": "操作系统类型",
    "sandbox_config": "实例配置", "generation": "实例代际", "envd_inject": "envd 注入设置",
    "enabled": "是否启用", "copy": "镜像复制目标", "registry_type": "镜像仓库类型", "acr_instance_id": "ACR 企业版实例 ID",
    "start_command": "启动命令", "ready_command": "就绪检查命令", "steps": "按顺序执行的构建步骤",
    "type": "步骤类型", "args": "步骤参数", "install_storage_clients": "是否安装存储客户端",
    "reason": "状态原因", "step": "对应步骤", "finished_at": "构建完成时间（UTC）。只在就绪、更新失败或首次构建失败且已记录时间时返回", "template_type": "模板类型",
    "tag": "快照标签", "cpu_count": "快照的 CPU 核数", "memory_mb": "实例网关的原始 `memoryMB` 值。分配的规格请读 `memory_size`", "source_sandbox_id": "源实例 ID",
    "volume_id": "存储卷 ID", "storage_class": "存储类型", "oss_volume_config": "OSS 卷配置",
    "agentic_fs_volume_config": "AgenticFS 卷配置", "juice_fs_volume_config": "JuiceFS 卷配置",
    "agentic_bucket_volume_config": "Agentic Bucket 卷配置", "bucket_name": "存放数据的 OSS Bucket 名称",
    "bucket_path": "Bucket 内路径", "agentic_bucket": "Agentic Bucket 名称", "endpoint": "Bucket 访问端点",
    "server_addr": "文件服务地址", "group_id": "用户组 ID", "agentic_space_id": "存储空间 ID",
    "access_point_id": "接入点 ID", "file_system_id": "文件系统 ID", "base_url": "服务基础地址", "remote_dir": "远端目录",
}

# Additional Python input rules that cannot be read from an individual schema field.
INPUT_GROUPS = {
    "CreateCustomDomain": '在 DNS 服务中为控制域名（如 `api.sandbox.example.com`）和通配域名（如 `*.sandbox.example.com`）分别设置平台为本账号和地域提供的 CNAME。证书须覆盖通配域名。创建时传入通配域名、非空证书名称、PEM 完整证书链，以及匹配的未加密 RSA 私钥。省略 `tls_config` 可使用平台的 TLS 设置。[自定义域名配置](https://help.aliyun.com/zh/agent-sandbox/custom-domain-name)',
    "CreateSandbox": "从 `template_id`、`template_name`、`snapshot_id`、`snapshot_name` 中选择一项。",
    "UpdateSandbox": "`timeout`、`idle_timeout`、`network`、`volume_mounts` 至少传一项。",
    "UpdateTeamQuota": "至少传一项配额。",
    "CreateVolume": "四种存储配置任选一项。",
}

INPUT_MEANING = {
    "transform": "访问该目标时对 HTTP 请求应用的转换",
    "tls_skip_verify": "是否跳过上游 TLS 证书校验",
    "headers": "要写入的请求头，按名称给出值",
    "header_value_replacements": "请求头值中的占位符替换规则",
    "placeholder": "待替换的占位符",
    "value": "填入占位符位置的请求头值",
    "fail_strategy": "托管身份处理失败时阻断或放行请求",
    "client_token": "同一次创建重试时复用的幂等标识",
    "volume_mounts": "按顺序指定的全部卷挂载项",
    "env_vars": "实例环境变量",
    "resource_tags": "资源标签",
    "iam": "实例身份设置",
    "template_id": "模板 ID",
    "template_name": "模板名称",
    "qos": "套餐",
    "ip_whitelist": "允许访问的 IP 范围",
    "ip_blacklist": "拒绝访问的 IP 范围",
    "managed_identity": "托管身份配置",
    "session_policy": "限制当前会话权限的策略",
    "role_domains": "角色适用域名列表",
    "m2m": "应用间授权配置",
    "user_federation": "用户联合授权配置",
    "custom_parameters": "授权请求使用的自定义参数",
    "authorization_state": "授权回调时核对的状态值",
    "callback_url": "授权完成后回调的地址",
    "user_assertion_ref": "用户身份断言的引用",
    "user_id": "用户 ID",
    "provider": "授权提供方",
    "scopes": "请求的授权范围",
    "credential_ref": "凭据引用",
    "ingress_vpc_config": "访问实例的入站 VPC 配置",
    "layer_template_mounts": "实例需要挂载的 Layer 模板和目标目录",
    "mount_dir": "实例内的挂载目录",
    "layer_templates": "需要挂载的 Layer 列表",
    "layer_template_id": "Layer 模板 ID",
    "registry_config": "镜像仓库连接设置",
    "auth_config": "镜像仓库认证信息",
    "user_name": "镜像仓库用户名",
    "password": "镜像仓库密码",
    "insecure": "是否跳过镜像仓库的证书验证",
    "token": "访问 JuiceFS 卷的令牌",
    "envd_inject": "是否注入 envd",
    "oauth": "OAuth 授权设置",
    "cert_config": "证书配置",
    "state": "状态筛选条件",
    "next_token": "上一页返回的游标",
    "volume_id": "卷 ID",
    "domain_name": "域名",
    "name": "名称",
    "description": "资源描述",
    "api_key_id": "API Key ID",
    "auto_resume": "是否允许通过访问自动恢复暂停的实例",
    "on_timeout": "超时后的处理方式",
    "ip_address": "IP 地址或网段",
    "expire_time": "到期时间",
    "args": "参数列表",
    "base_url": "挂载服务地址",
    "timeout": "超时秒数",
    "snapshot_id": "快照 ID",
    "snapshot_name": "快照名称",
    "sandbox_id": "实例 ID",
    "team_id": "团队 ID"
}

INPUT_FIELDS = {
    ("ListCustomDomains", "max_results"): '每页最多返回的记录数。',
    ("ListCustomDomains", "next_token"): '下一页分页标记，供后续查询使用。',
    ("ListCustomDomains", "page_number"): '数字分页的页号，从 1 开始。',
    ("ListCustomDomains", "page_size"): '数字分页的每页条数。',
    ("CreateCustomDomain", "domain_name"): '自定义域名。',
    ("CreateCustomDomain", "description"): '自定义域名的描述信息。',
    ("CreateCustomDomain", "cert_config"): '域名使用的 HTTPS 证书配置。',
    ("CreateCustomDomain", "tls_config"): '域名使用的 TLS 协议配置。',
    ("GetCustomDomain", "domain_name"): '自定义域名',
    ("UpdateCustomDomain", "domain_name"): '域名。',
    ("UpdateCustomDomain", "description"): '自定义域名的新描述信息。',
    ("UpdateCustomDomain", "cert_config"): '域名使用的新 HTTPS 证书配置。传入后整体覆盖原有配置。',
    ("UpdateCustomDomain", "tls_config"): '域名使用的新 TLS 协议配置。传入后整体覆盖原有配置。',
    ("DeleteCustomDomain", "domain_name"): '要删除的域名。',
    ("ChangeResourceGroup", "resource_type"): '资源类型',
    ("ChangeResourceGroup", "resource_id"): '资源 ID',
    ("ChangeResourceGroup", "new_resource_group_id"): '新资源组Id',
    ("GetMetricData", "team_id"): '按 Team 查询时填写。省略时查询当前账号。账号配额和 Team 配额须分别查询。',
    ("GetMetricData", "template_id"): '要查询的模板 ID。请同时填写模板所属的 teamID。',
    ("GetMetricData", "sandbox_plan"): '按沙箱版本查询沙箱数量。仅适用于 sandboxCount，可选 eco、std、pro、ent。',
    ("GetMetricData", "group_by"): '例如，按 teamID 分组可分别查看各 Team 的指标。可组合最多 4 个不同的分组键，可用键因指标而异。不填时返回查询范围的整体结果。',
    ("GetMetricData", "metric_names"): '每次请求指定 1～16 个不同的指标名称。可选指标及适用范围见监控指标目录。',
    ("GetMetricData", "sandbox_id"): '要查询的沙箱 ID。请同时填写所属的 teamID 和 templateID，并选择支持按沙箱查询的指标。',
    ("GetMetricData", "period"): '单点和时序查询均须填写。时序查询中表示相邻数据点的间隔，单位为秒。可选值为 60、300、900、1800、3600、86400。',
    ("GetMetricData", "time"): '单点查询的时刻，填写当前或过去的 UTC 时间，精确到秒。省略 time、startTime 和 endTime 时，查询当前时刻。',
    ("GetMetricData", "start_time"): '时序查询的开始时间，包含此时刻。请按示例填写 UTC 时间，精确到秒，并同时填写 endTime。',
    ("GetMetricData", "end_time"): '时序查询的结束时间，区间不含此时刻。使用 UTC 整秒时间，须晚于 startTime。一次最多查询 7 天。区间须包含至少一个按 period 对齐的时间点，且这些时间点不能晚于当前时间。',
    ("GetResourceUsage", "team_id"): '按 Team 查询时填写。省略时查询当前账号。',
    ("GetResourceUsage", "template_id"): '要查询的模板 ID。请同时填写模板所属的 teamID。',
    ("GetResourceUsage", "snapshot_id"): '指定要查询历史用量的快照 ID。',
    ("GetResourceUsage", "sandbox_plan"): '要查询的沙箱版本，可选 eco、std、pro、ent。',
    ("GetResourceUsage", "group_by"): '可按 teamID、templateID、snapshotID、sandboxPlan 的任意组合分组，各键只填一次。不填时按整个查询范围汇总。按 snapshotID 分组时，仅返回关联到快照的用量。',
    ("GetResourceUsage", "usage_names"): '每次请求指定 1～8 个不同的用量项名称。可选用量项见资源用量指标目录。',
    ("GetResourceUsage", "start_time"): '查询的开始时间，包含此时刻。请填写 UTC 整点，例如 00:00 UTC。',
    ("GetResourceUsage", "end_time"): '查询的结束时间，区间不含此时刻。请填写 UTC 整点，最晚可填当前小时的起点。一次可查询最多 7 天，结束时间须晚于开始时间。',
    ("GetResourceUsage", "granularity"): '选 All 可查看整个查询区间的累计用量。选 Hour 按小时查看。选 Day 从 startTime 起每 24 小时汇总，最后一段可不足 24 小时。',
    ("CreateApiKey", "allowed_vpcs"): "省略、传 None 或 [] 均允许从任意 VPC 使用",
    ("UpdateApiKey", "ip_whitelist"): "与黑名单不能同时非空。传列表时，未填或为 None 的黑名单会清空",
    ("UpdateApiKey", "ip_blacklist"): "传列表时，未填或为 None 的白名单会清空。两份名单都未传列表时保留原值",
    ("UpdateApiKey", "allowed_vpcs"): "省略或传 None 保留，[] 清空",
    ("UpdateTeamQuota", "cpu"): "单位 vCPU。与 memory_size 同时传 -1 可清除两项配额",
    ("UpdateTeamQuota", "memory_size"): "单位 MB",
    ("UpdateTeamQuota", "scaling_cpu_per_minute"): "每分钟可新增的 vCPU 核数。0 禁止增加，-1 使用账号共享额度，省略或传 None 保留",
    ("CreateSandbox", "snapshot_name"): "用于创建实例的快照名称，格式 `TeamName/name[:tag]`",
    ("CreateSandbox", "sandbox_id"): "自定义实例 ID",
    ("CreateSandbox", "timeout"): "总时长（秒）。省略或传 0 时使用地域默认值，1 至 59 按 60 秒计算",
    ("CreateSandbox", "idle_timeout"): "空闲时长（秒），须小于实际总时长",
    ("CreateSandbox", "paused_retention"): "暂停后的保留秒数",
    ("CreateSandbox", "metadata"): "自定义键值，不能使用平台保留键",
    ("ListSandboxes", "state"): "按状态筛选，每个值对应一个 `state` 查询参数。空列表和省略都不发送 `state`，结果可包含仍可见的 `terminated` 记录",
    ("UpdateSandbox", "sandbox_id"): "该团队中正在运行、创建来源明确为 `pop` 的实例 ID。可见且非终态的实例若来源为 `e2b`、缺失或未知，服务返回 403。实例代际和 SDK 版本都不能确定创建来源",
    ("UpdateSandbox", "timeout"): "总时长（秒）。1 至 59 按 60 秒计算",
    ("UpdateSandbox", "idle_timeout"): "空闲时长（秒），须小于实际总时长。None 取消空闲超时",
    ("UpdateSandbox", "network"): "完整的新网络规则",
    ("UpdateSandbox", "volume_mounts"): "完整挂载列表，原有项顺序不变，新卷加在末尾",
    ("PauseSandbox", "memory"): "支持的模板可传 False，仅保存文件系统",
    ("ConnectSandbox", "memory"): "从仅保留文件系统的暂停状态恢复时传 False",
    ("ConnectSandbox", "timeout"): "运行秒数，仅延长剩余运行时间",
    ("AllocateSandboxL4Endpoint", "sandbox_id"): "创建时已设置 ingress_vpc_config 的运行中实例 ID",
    ("AllocateSandboxL4Endpoint", "internal_port"): "不能映射管理端口 49983",
    ("AllocateSandboxL4Endpoint", "protocol"): "仅支持 TCP，大小写均可",
    ("CreateTemplate", "qos"): "当前服务合同仅为 Layer 声明空值，普通模板应省略。SDK 保留字符串和显式 None，由服务端判断是否接受",
    ("CreateTemplate", "build_config.vpc_config"): "构建时访问镜像仓库的网络。Layer 填写此项时需提供以下三个字段",
    ("CreateTemplate", "build_config.registry_config.auth_config"): "Layer 使用认证时同时传入用户名和密码。无需认证时可省略或传空字典",
    ("CreateTemplate", "name"): "团队内唯一的模板名称",
    ("CreateTemplate", "build_config"): "image 必填。普通模板也可传 `client.Template().from_image(image)` 返回的配方",
    ("CreateTemplate", "runtime_config"): "Layer 模板只可省略或传 None",
    ("CreateTemplate", "template_type"): "Layer 的 build_config 仅接受 image、vpc_config、registry_config",
    ("ListTemplates", "team_id"): "仅列出该 Team 中可见的二代普通模板和 Layer",
    ("GetTemplate", "template_id"): "二代普通模板或 Layer 的 ID。一代或代际不明的普通模板返回 404",
    ("UpdateTemplate", "template_id"): "支持更新的二代普通模板 ID。一代、代际不明的普通模板和 Layer 返回 400，仅修改套餐也受此限制",
    ("DeleteTemplate", "template_id"): "二代普通模板或 Layer 的 ID。一代或代际不明的普通模板返回 404",
    ("UpdateTemplate", "runtime_config"): "省略的字段保留原值。允许为空的字段传 None 恢复默认值，列表须完整填写",
    ("UpdateTemplate", "build_config"): "省略的字段保留原值。允许为空的字段传 None 恢复默认值，列表须完整填写",
    ("UpdateTemplate", "qos"): "普通模板套餐。单独传入，None 恢复默认值",
    ("CreateSnapshot", "sandbox_id"): "该团队中创建来源明确为 `pop` 的实例 ID。可见实例若来源为 `e2b`、缺失或未知，服务返回 403",
    ("CreateSnapshot", "snapshot_retention"): "快照保留秒数，省略时使用地域默认值",
    ("CreateVolume", "role"): "OSS、Agentic Bucket 或 AgenticFS 使用的角色 ARN",
    ("CreateVolume", "vpc_config"): "AgenticFS 或 JuiceFS 使用的 VPC 配置",
    ("UpdateVolume", "volume_id"): "状态为 AVAILABLE 或 ERROR 的卷 ID",
    ("UpdateVolume", "role"): "省略保留，None 清除",
    ("UpdateVolume", "vpc_config"): "省略保留，None 清除。传字典时填写完整配置",
}

MODEL_NOTES = {
    "CreateLayerTemplateBuildConfig": "镜像仓库需要认证时，在 `registry_config[\"auth_config\"]` 中同时填写 `user_name` 和 `password`。其他情况下可省略或传空字典。",
    "OAuthConfiguration": "`user_assertion_ref` 和 `user_id` 最多填一项。`authorization_state` 和 `callback_url` 需同时填写，后者使用 URI。",
    "SandboxVolumeMount": "`name` 填当前 Team 的卷名，`path` 填实例内的绝对路径。同一卷可以挂到不同目录，每个目录只可使用一次。根目录、系统目录和隐藏目录不能挂载。",
    "TemplateBuildStep": (
        "按列表顺序执行。每个 `args` 都是字符串列表，字符串不能含空字符。自定义步骤只支持 `linux-amd64`，整份步骤按服务的 JSON 格式计算最多 16 KiB。\n\n"
        "| type | args 的值及顺序 |\n| --- | --- |\n"
        "| `USER` | 用户名或十进制 UID，可附同类型的组，如 `app:app` 或 `1000:1000`。可选第二项是字符串 `\"true\"` 或 `\"false\"`，控制免密 sudo。 |\n"
        "| `WORKDIR` | 一个非空路径。相对路径基于当前工作目录，初始目录为根目录。 |\n"
        "| `ENV` | 一对或多对键和值，项数为偶数，例如 `[\"MODE\", \"test\"]`。键符合 `^[A-Za-z_][A-Za-z0-9_]*$`，值允许空字符串，不能含 CR、LF 或 NUL。 |\n"
        "| `RUN` | 第一项为非空命令，可选第二项为本条命令使用的用户名或十进制 UID。省略或传空字符串沿用当前用户。 |"
    ),
}

NULL_INPUTS = {"CreateApiKey": {"allowedVpcs"}, "UpdateApiKey": {"ipWhitelist", "ipBlacklist", "allowedVpcs"}}


def snake(name):
    name = re.sub(r"(.)([A-Z][a-z]+)", r"\1_\2", name)
    return re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", name).lower()


def ref_name(schema):
    return schema["$ref"].rsplit("/", 1)[-1]


def resolved(schema, definitions):
    return definitions[ref_name(schema)] if "$ref" in schema else schema


def accepts_null(schema, definitions):
    if schema.get("nullable") or schema.get("type") == "null":
        return True
    if "$ref" in schema:
        return accepts_null(definitions[ref_name(schema)], definitions)
    if "allOf" in schema:
        return all(accepts_null(part, definitions) for part in schema["allOf"])
    return any(accepts_null(part, definitions) for key in ("anyOf", "oneOf") for part in schema.get(key, []))


def shape_type(schema, definitions):
    schema = resolve(schema, definitions)
    if schema.get("enum") == [None]:
        return "None"
    if schema.get("type") == "array":
        kind = "list[" + shape_type(schema["items"], definitions) + "]"
    elif schema.get("type") == "object" or "properties" in schema:
        extra = schema.get("additionalProperties")
        kind = "dict[str, " + shape_type(extra, definitions) + "]" if isinstance(extra, dict) else "dict"
    else:
        kind = {"string": "str", "integer": "int", "number": "int 或 float", "boolean": "bool"}.get(schema.get("type"), "JSON")
    return kind + (" / None" if accepts_null(schema, definitions) else "")


def rules(schema):
    labels = {"default":"服务默认", "minimum":"≥", "maximum":"≤", "minLength":"最少字符",
              "maxLength":"最多字符", "minItems":"最少项", "maxItems":"最多项", "minProperties":"最少字段",
              "maxProperties":"最多字段", "pattern":"正则", "format":"格式"}
    values = [f"{label} `{str(schema[k]).replace('|', '&#124;')}`" for k, label in labels.items() if k in schema]
    if schema.get("enum") and schema["enum"] != [None]:
        values.append("服务列出的值 " + "、".join(f"`{v}`" for v in schema["enum"] if v is not None))
    if "multipleOf" in schema:
        values.append(f"须为 `{schema['multipleOf']}` 的整数倍")
    if schema.get("uniqueItems"):
        values.append("元素唯一")
    for child, label in (("items", "每项"), ("additionalProperties", "每个字典值")):
        if isinstance(schema.get(child), dict):
            limits = rules(schema[child])
            if limits != "—":
                values.append(label + limits)
    return "，".join(values) or "—"


def children(schema, definitions, prefix):
    """Describe input dictionaries at their call site, including arrays and keyed rules."""
    schema = resolve(schema, definitions)
    if "items" in schema:
        yield from children(schema["items"], definitions, prefix + "[]")
    if isinstance(schema.get("additionalProperties"), dict):
        yield from children(schema["additionalProperties"], definitions, prefix + "[host]")
    for wire, value in schema.get("properties", {}).items():
        key = prefix + "." + snake(wire)
        required = "必填" if wire in schema.get("required", []) else "非必填"
        yield key, wire, "", shape_type(value, definitions), required, rules(resolve(value, definitions))
        yield from children(value, definitions, key)


def method_map():
    result = {}
    for cls in ast.parse(RESOURCES.read_text()).body:
        if not isinstance(cls, ast.ClassDef) or cls.name.startswith("Async"):
            continue
        for method in cls.body:
            if not isinstance(method, ast.FunctionDef):
                continue
            for call in ast.walk(method):
                if not isinstance(call, ast.Call):
                    continue
                for arg in call.args:
                    if isinstance(arg, ast.Constant) and arg.value in EXAMPLES:
                        result[arg.value] = (cls.name, method.name, ast.unparse(method.returns))
    if set(result) != set(EXAMPLES):
        raise ValueError(f"Missing public Python entry points for {sorted(set(EXAMPLES) - set(result))}")
    return result


def root_parameters(path_item, operation, components):
    parameters = {}
    definitions = components["schemas"]
    for raw in [*path_item.get("parameters", []), *operation.get("parameters", [])]:
        param = resolved(raw, components["parameters"])
        wire, location = param["name"], param["in"]
        shape = param.get("schema", param.get("content", {}).get("application/json", {}).get("schema", {}))
        code = rules(shape)
        parameters[wire] = (snake(wire), wire, location, shape_type(shape, definitions), "必填" if param.get("required") or location == "path" else "非必填", code)
        for row in children(shape, definitions, snake(wire)):
            parameters[row[0]] = row
    body = operation.get("requestBody", {}).get("content", {}).get("application/json", {}).get("schema", {})
    obj = resolved(body, definitions)
    branches = [resolved(x, definitions) for x in obj.get("oneOf", []) if "$ref" in x] or [obj]
    def branch_name(branch):
        template_type, = branch["properties"]["templateType"]["enum"]
        return {"default": "普通模板", "layer": "Layer 模板"}[template_type]

    for wire in dict.fromkeys(name for branch in branches for name in branch.get("properties", {})):
        declared = [b for b in branches if wire in b.get("properties", {})]
        shapes = [b["properties"][wire] for b in declared]
        require = [wire in b.get("required", ()) for b in declared]
        presence = "必填" if all(require) else "非必填"
        if len(declared) != len(branches):
            presence = "仅适用于 " + "、".join(branch_name(b) for b in declared) + "，" + presence
        elif any(require) and not all(require):
            presence = "，".join(branch_name(b) + ("必填" if r else "非必填") for b, r in zip(declared, require))
        types = " / ".join(dict.fromkeys(shape_type(shape, definitions) for shape in shapes))
        limits = [rules(resolve(shape, definitions)) for shape in shapes]
        limit = limits[0]
        if len(set(limits)) > 1:
            limit = "，".join(branch_name(b) + " " + rule for b, rule in zip(declared, limits) if rule != "—")
        if operation["operationId"] == "CreateTemplate" and wire == "qos":
            types = "str / None"
        parameters[wire] = (snake(wire), wire, "JSON", types, presence, limit)
        nested = {}
        for branch, shape in zip(declared, shapes):
            for row in children(shape, definitions, snake(wire)):
                nested.setdefault(row[0], []).append((branch, row))
        for key, entries in nested.items():
            _, field, location, kind, needed, limits = entries[0][1]
            if len(entries) < len(branches):
                needed = "仅适用于 " + "、".join(branch_name(b) for b, _ in entries) + "，" + needed
            elif any(row[4] != needed for _, row in entries):
                needed = "，".join(branch_name(b) + row[4] for b, row in entries)
            parameters[key] = (key, field, location, kind, needed, limits)
    return list(parameters.values())


def output_object(shape, schemas):
    """Preserve required fields added where a shared result type is used."""
    obj = resolved(shape, schemas)
    if "allOf" not in obj:
        return obj
    fields, required = {}, set()
    for part in [*obj["allOf"], obj]:
        parent = resolved(part, schemas)
        fields.update(parent.get("properties", {}))
        required.update(parent.get("required", []))
    return {**obj, "properties": fields, "required": required}


def output_type(shape, name, writer):
    obj = resolved(shape, writer.outputs)
    if obj.get("type") == "array":
        kind = "list[" + output_type(obj["items"], name + "Item", writer) + "]"
    elif output_object(shape, writer.outputs).get("properties"):
        kind = writer.type_for({k: v for k, v in shape.items() if k != "nullable"}, name, True)
    elif obj.get("type") == "object":
        item = obj.get("additionalProperties", {})
        kind = f"dict[str, {output_type(item, name + 'Value', writer) if isinstance(item, dict) and item else 'Any'}]"
    else:
        kind = {"integer": "int", "number": "int 或 float", "string": "str", "boolean": "bool"}[obj["type"]]
    return kind + (" 或 None" if accepts_null(shape, writer.outputs) else "")


def result_fields(shape, model, prefix, writer, *, page=False):
    obj = output_object(shape, writer.outputs)
    for wire, field in obj["properties"].items():
        if field.get("writeOnly"):
            continue
        key = snake(wire)
        path = prefix + "." + key
        child = resolved(field, writer.outputs)
        hint = model + pascal(wire)
        kind = output_type(field, hint, writer)
        required = wire in obj.get("required", ())
        presence = "必返" if required else "可缺"
        meaning = REGIONAL_OUTPUT.get(model, {}).get(key, OUTPUT_MEANING[key])
        if model.startswith("CustomDomain") or model == "RegionalCustomDomainRespInfo":
            meaning = DOMAIN_OUTPUT.get(key, meaning)
        if page and child.get("type") == "array":
            presence = "成功读页时必返"
        if page and not required and key in {"code", "message", "request_id"}:
            kind, presence = "str 或 None", "缺值时为 None"
            if key == "request_id":
                meaning = "请求 ID。正文未返回时读取响应头"
        if model == "SnapshotInfo" and key == "memory_mb":
            meaning = "创建快照时的内存规格"
        if model == "TemplateInfo" and key == "qos":
            presence = "普通模板必返，Layer 模板省略"
        if model == "TemplateInfo" and key == "template_type":
            presence = "必返"
            meaning = "模板类型，例如 `default`、`layer`。服务省略该字段或返回空字符串时按 `default` 读取，其他字符串原样保留"
        if model == "QuotaUsageInfo" and key == "scaling_cpu_per_minute":
            meaning = "团队独占 CPU 创建额度中已消耗、尚未回补的核数"
        if model == "PublicTemplateRuntimeConfigInfo" and key == "allowed_vpcs":
            meaning = "允许入站访问模板所建实例的来源 VPC ID"
        if child.get("enum") and key != "template_type":
            values = "、".join(f"`{value}`" for value in child["enum"])
            if field.get("$ref", "").endswith("/SandboxState"):
                meaning += "。已知状态包括 " + values + "，也可返回其他状态"
            else:
                meaning += "。取值为 " + values
        elif child.get("format") == "date-time":
            meaning += "（RFC 3339）"
        yield path, kind, presence, meaning
        nested = child.get("items", field)
        if output_object(nested, writer.outputs).get("properties"):
            collection = child.get("type") == "array"
            nested_prefix = ("item" if page else path + "[]") if collection else path
            nested_model = output_type(nested, hint + ("Item" if collection else ""), writer)
            yield from result_fields(nested, nested_model, nested_prefix, writer)


def metadata_fields(prefix, required_id, projected):
    return [
        (prefix + ".api_metadata", "ApiMetadata", "必返", "本次调用的响应信息"),
        (prefix + ".api_metadata.status_code", "int", "必返", "HTTP 状态码"),
        (prefix + ".api_metadata.header_values", "dict[str, list[str]]", "必返", "按头名称保留多个值，过滤敏感头"),
        (prefix + ".api_metadata.headers", "dict[str, str]", "必返", "已过滤敏感头的响应头字典"),
        (prefix + ".api_metadata.request_id", "str", "必返" if required_id else "可缺", "服务返回的请求 ID"),
        (prefix + ".api_metadata.envelope_fields", "Mapping[str, Any]", "必返", "资源之外的响应字段" if projected else "空映射"),
        (prefix + ".extra_fields", "dict[str, Any]", "必返", "服务返回的其他字段，可以为空字典"),
    ]


def return_table(action, returns, schema, writer):
    obj = output_object(schema, writer.outputs)
    required_id = "requestId" in obj.get("required", ())
    prefix = "result"
    model = returns
    page = returns.startswith("CloudPaginator[")
    rows = []
    if page:
        item, model = returns.removeprefix("CloudPaginator[").removesuffix("]").split(", ")
        prefix = "page"
        label = f"`{returns}`，异步返回 `AsyncCloudPaginator[{item}, {model}]`。`pages.next_items()` 返回 `list[{item}]`。`page` 指 `pages.last_result`，`item` 指本页的一项。"
        rows.extend([
            ("pages.has_next", "bool", "必返", "能否继续读取下一页"),
            ("pages.next_token", "str 或 None", "必返", "下一次查询的游标"),
            ("pages.last_result", model, "首次读页前为 UNSET", "最近读取的页"),
            ("pages.last_metadata", "ApiMetadata", "首次读页前为 UNSET", "最近读取的页的响应信息"),
            ("pages.pagination_error", "PaginationContractError 或 None", "必返", "记录列表缺失或游标重复时的异常"),
        ])
        if action in {"ListSandboxes", "ListSnapshots"}:
            rows.extend([
                ("pages.query", "dict", "必返", "原始查询的副本，保存 Team、已传的业务筛选、页大小和初始游标。修改副本不会改变下一页查询"),
                ("pages.limit", "int", "可缺", "调用时指定的 max_results，省略时为 UNSET"),
            ])
        if action == "ListSnapshots":
            rows.extend([
                ("pages.name", "str", "可缺", "调用时指定的快照名称，省略时为 UNSET"),
                ("pages.sandbox_id", "str", "可缺", "调用时指定的源实例 ID，省略时为 UNSET"),
            ])
    elif action in {"CreateSandbox", "ConnectSandbox"}:
        prefix, model = "sb.result", "SandboxConnectionResult"
        label = "默认返回 `Sandbox`，异步返回 `AsyncSandbox`。指定插件时返回插件定义的实例类型。传 `data_plane=None` 时仅保留控制能力。下表的 envd 地址、文件、命令和终端成员仅适用于提供这些能力的接口。"
        rows.extend([
            ("sb.sandbox_id", "str", "必返", "实例 ID"),
            ("sb.team_id", "str", "必返", "团队 ID"),
            ("sb.sandbox_domain", "str", "必返", "实例流量入口的基础域名"),
            ("sb.traffic_access_token", "str 或 None", "必返", "受保护业务端口的访问令牌"),
            ("sb.envd_api_url", "str", "有数据接口地址时可读", "命令、文件和终端的数据接口地址"),
            ("sb.envd_direct_url", "str", "有直连地址时可读", "签名文件 URL 使用的地址"),
            ("sb.commands", "Commands / AsyncCommands", "已连接数据接口时可用", "执行或连接命令"),
            ("sb.files", "Filesystem / AsyncFilesystem", "已连接数据接口时可用", "读写文件和目录"),
            ("sb.pty", "Pty / AsyncPty", "已连接数据接口时可用", "操作伪终端"),
            (prefix, model, "必返", "创建或连接实例的结果"),
        ])
    elif action in PROJECTIONS:
        member, model = PROJECTIONS[action]
        schema = obj["properties"][member]
        label = f"`{model}`。"
    elif returns == "OperationSuccessResult":
        label = "`OperationSuccessResult`。可用 `result.code` 或 `result[\"code\"]` 读取，同样适用于 `message`、`request_id`。"
    else:
        label = f"`{model}`。"
    rows.extend(result_fields(schema, model, prefix, writer, page=page))
    rows.extend(metadata_fields(prefix, required_id, action in PROJECTIONS))
    if action in PROJECTIONS:
        for wire in ("code", "message", "requestId"):
            rows.append((f'result.api_metadata.envelope_fields["{wire}"]', "str", "必返", OUTPUT_MEANING[snake(wire)]))
    return [
        "", "**出参**　" + label, "", "| 出参字段 | Python 类型 | 返回情况 | 含义 |", "| --- | --- | --- | --- |",
        *[f"| `{path}` | `{kind.replace(' 或 ', '` 或 `').replace(' / ', '` / `')}` | {condition} | {meaning} |"
          for path, kind, condition, meaning in rows],
    ]


RESOURCE_FILES = {
    "Sandbox": "sandbox", "Template": "template", "Team": "team", "ApiKey": "api-key",
    "Quota": "quota", "Volume": "volume", "Snapshot": "snapshot", "CustomDomain": "custom-domain",
    "ResourceGroup": "resource-group", "Metrics": "metrics", "ResourceUsage": "resource-usage",
}


def resource_header(resource):
    lines = [f"# {resource}", "",
             "[控制方法与请求 ID](control.md) · [配置与权限](configuration.md) · [分页](pagination.md)", ""]
    if resource in ("Sandbox", "Template"):
        lines.extend(["[完整示例：从镜像创建模板、等待就绪、运行命令并清理](template-to-sandbox.md)", ""])
    if resource == "Sandbox":
        lines.extend(["[选择数据面插件与管理本地会话](client-options.md#为沙箱选择数据面插件)", ""])
    if resource == "Template":
        lines.extend(["[镜像、构建步骤和就绪检查的配方写法](recipes.md)", ""])
    version = "2026-08-20" if resource in ("CustomDomain", "ResourceGroup", "Metrics", "ResourceUsage") else "2026-12-15"
    lines.extend([f"使用所选地域的 `{version}` 接口。表中业务取值和范围由服务端判定，嵌套字段的必填条件在填写父对象时生效。"
                  "示例中的 ID 和资源名称请换成自己的值。未附实际输出的示例仅展示调用和取值方式。", ""])
    return lines


def reference_pages(index, resources):
    """Keep old method links usable while distributing the reference by resource."""
    files = {}
    for name, lines in resources.items():
        filename = RESOURCE_FILES[name] + ".md"
        index.extend(["", f"## {name}", ""])
        for line in lines:
            if line.startswith("## "):
                method = line[3:].strip("`")
                anchor = method.lower().replace(".", "")
                index.extend([f'<a id="{anchor}"></a>', f'- [`{method}`]({filename}#{anchor})', ""])
        files[filename] = "\n".join(lines).strip() + "\n"
    files["control.md"] = "\n".join(index).strip() + "\n"
    return files

def render():
    spec = json.loads(SPEC.read_text())
    regional = json.loads((ROOT / "specs/regional-operations-2026-08-20.json").read_text())
    spec["components"]["schemas"].update(regional["schemas"])
    spec["paths"].update(regional["paths"])
    components, methods = spec["components"], method_map()
    definitions = components["schemas"]
    outputs, _ = response_definitions(definitions)
    writer = ModelWriter(definitions, outputs)
    operations = {}
    for path, path_item in spec["paths"].items():
        for verb, op in path_item.items():
            if isinstance(op, dict) and "operationId" in op and op.get("x-sandbox-sdk-expose", True):
                operations[op["operationId"]] = (verb.upper(), path, path_item, op)
    if set(EXAMPLES) != set(methods) or not methods.keys() <= operations.keys():
        raise ValueError("Every SDK method needs a documented example and an exposed POP operation")
    lines = ["""# 控制方法、参数与返回值

本版的域名、资源组变更、指标和资源用量使用所在地域的 Sandbox/2026-08-20 接口。其他控制方法请使用已开放 `2026-12-15` API 的地域。若遇到 `InvalidVersion`，可先用团队列表检查地域支持情况。[检查地域](README.md#判断地域是否提供此版本)

## 按任务查找方法

| 任务 | 方法入口 |
| --- | --- |
| 创建、连接、查询、暂停或释放实例 | [Sandbox](#sandbox) |
| 创建、查询、更新或删除模板 | [Template](#template) |
| 管理团队和团队凭据 | [Team](#team) · [ApiKey](#apikey) |
| 查询或调整团队配额 | [Quota](#quota) |
| 管理卷和实例快照 | [Volume](#volume) · [Snapshot](#snapshot) |
| 管理自定义域名、移动团队资源组、查询指标和用量 | [CustomDomain](#customdomain) · [ResourceGroup](#resourcegroup) · [Metrics](#metrics) · [ResourceUsage](#resourceusage) |
| 执行命令、操作文件和终端 | [实例方法](data-examples.md) |

## 如何调用资源方法

```python
import os

from agent_sandbox_sdk import AgentSandbox

client = AgentSandbox(endpoint=os.environ["SANDBOX_POP_ENDPOINT"])
```

把示例中的资源 ID 和镜像地址 `image` 换成自己的值。创建 OSS 卷时，`oss_volume_config={"bucket_name": "你的存储桶名称", "endpoint": "oss-cn-hangzhou.aliyuncs.com"}`，`role_arn` 是用于挂载的角色 ARN。设置配额时，`cpu_limit` 以 vCPU 为单位，`memory_limit_mb` 以 MB 为单位。

异步查询用 `await client.AsyncTeam.get_info(...)`。同步和异步的 `list(...)` 都直接返回分页器 `pages`。用 `pages.has_next` 判断是否还有下一页。

| 分页方法 | 入参 | 出参 |
| --- | --- | --- |
| `pages.next_items()`，异步为 `await pages.next_items()` | `request_timeout`、`api_headers`（均可省略） | 本页记录列表。例如 `Team.list` 对应 `list[TeamInfo]`。 |

在 `list(..., api_headers=headers)` 设置的请求头适用于每一页。用 `pages.next_items(api_headers=overrides)` 覆盖本页的同名请求头，其他请求头继续发送。下一页沿用列表的设置。

各方法还可传 `request_timeout`（请求超时秒数）和 `api_headers`（请求头字典）。支持 `client_token` 的地域允许在 24 小时内对同一次创建使用相同值和参数重试。

嵌套输入用字典填写，字段随各个方法列出。`[]` 表示列表项，`[host]` 表示按目标主机填写的规则。`env_vars` 和 `metadata` 中自定义的键保持原样。

Team、ApiKey、Template、Sandbox、Volume 和 Snapshot 列表都可以用 `max_results` 指定每页条数，用 `next_token` 续读。手动续读时保留原来的地域、Team、筛选条件和每页条数，原样传回上一页的非空游标。不要解析游标或在不同接口之间复用。CustomDomain 另支持按页码和每页条数查询。

### 读取请求 ID 和公共响应信息

创建或连接实例后读 `sb.result.api_metadata`。其他成功响应读 `result.api_metadata`，读取一页后用 `pages.last_metadata` 取得该页的信息。每次响应均可读取 `status_code` 和 `request_id`。

```python
from agent_sandbox_sdk import CloudApiError

try:
    client.Team.list(max_results=1).next_items()
except CloudApiError as error:
    print(error.status_code, error.code, error.request_id)
```

服务错误的 `error.code` 保留响应正文中的业务码类型。数字按数值读取，字符串按字符串读取，省略时为 `UNSET`。HTTP 状态码单独从 `error.status_code` 读取。

参数绑定时产生的本地异常没有云端请求 ID。服务已响应但必需字段缺失时，可从 `CloudResponseContractError` 读取 `field_path` 和当次请求 ID。实例内命令、文件和终端的错误使用相应的数据接口。[实例方法](data-examples.md)

出参表使用 Python 属性名。`可缺` 表示缺少该字段时读取为 `UNSET`，标明“缺值时为 None”的字段直接返回 `None`。嵌套字段的返回情况以父对象有值为前提，`[]` 表示列表中的一项。资源和列表项也可通过 `api_metadata`、`extra_fields` 读取响应信息和其他字段。"""]
    index, resources = lines, {}
    groups = ["Sandbox", "Template", "Team", "ApiKey", "Quota", "Volume", "Snapshot", "CustomDomain", "ResourceGroup", "Metrics", "ResourceUsage"]
    for resource in groups:
        lines = resources[resource] = resource_header(resource)
        if resource == "CustomDomain":
            lines.extend(["", CUSTOM_DOMAIN_INTRO])
        for action, args in EXAMPLES.items():
            group, method, returns = methods[action]
            if group != resource:
                continue
            _, _, path_item, op = operations[action]
            lines.extend([f"## `{group}.{method}`", "", ("**入参**　" + INPUT_GROUPS.get(action, "")).rstrip()])
            lines.extend(["", "| 入参 | Python 类型 | 填写条件 | 含义和取值 |", "| --- | --- | --- | --- |"])
            for name, wire, _, typ, required, limits in root_parameters(path_item, op, components):
                if wire in NULL_INPUTS.get(action, set()) and "None" not in typ:
                    typ += " / None"
                if action == "CreateTemplate" and name == "build_config":
                    typ += " / FinalTemplateRecipe"
                meaning = INPUT_FIELDS.get((action, name)) or INPUT_MEANING.get(snake(wire)) or OUTPUT_MEANING.get(snake(wire))
                if meaning:
                    limits = meaning if limits == "—" else f"{meaning.rstrip('。')}。{limits}"
                lines.append(f"| `{name}` | `{typ}` | {required} | {limits} |")
            lines.extend([
                "| `request_timeout` | `float` | 非必填 | 本次控制请求的超时秒数 |",
                "| `api_headers` | `dict[str, str]` | 非必填 | 本次控制请求的附加请求头 |",
            ])
            if action in {"CreateSandbox", "ConnectSandbox"}:
                lines.extend([
                    "| `data_plane` | `DataPlanePlugin` 或 `None` | 非必填 | 本次创建或按 ID 连接使用的[数据面插件](client-options.md#为沙箱选择数据面插件)。省略时沿用客户端设置，传 None 仅管理实例。已绑定的 sb.connect() 沿用原插件 |",
                    "| `envd_url` | `str` | 非必填 | 该实例用于健康检查、文件 HTTP 和 RPC 的 envd 地址 |",
                    "| `envd_direct_url` | `str` | 非必填 | 生成上传和下载链接所用的外部实例地址 |",
                    "| `envd_version` | `str` | 非必填 | 该实例运行的 envd 版本 |",
                    "| `proxy` | `str` | 非必填 | 用于本次控制请求及新实例句柄的 HTTP 或 SOCKS5 代理 URL |",
                    "| `logger` | `logging.Logger` | 非必填 | 接收控制和实例请求的日志 |",
                ])
            if action == "ConnectSandbox":
                lines.append("| `retries` | `int` | 非必填 | 同一实例连接收到 HTTP 429 时允许的重试次数。服务须提供有效的 Retry-After 秒数且等待不超出期限。默认 0 |")
            if action == "CreateSandbox":
                lines.extend([
                    "| `cpu` | `int / float` | 非必填 | 与 `memory_size` 同传，从已有模板中选择该 vCPU 规格，可含小数 |",
                    "| `memory_size` | `int` | 非必填 | 与 `cpu` 同传，所需内存容量（MB） |",
                    "", "省略 `cpu` 和 `memory_size` 时，直接按提供的模板或快照创建实例。显式填写两项时，SDK 根据云端模板实际规格选择一个物理模板 ID，再提交创建请求；这两个选档参数不写入实例请求体，也不修改模板规格或创建新模板。快照来源不能配选档参数。",
                    "", "按 ID 选档需要 `sandbox:GetTemplate`；切换到同一多规格模板的其他档位还需要 `sandbox:ListTemplates`。按名称选档会分页查询指定 Team 的模板（需要 `sandbox:ListTemplates`），列表缺少规格时再查询相关模板详情。可使用普通物理模板名称，或 preview 创建且云端标签仍完整的多规格模板公开名。仅当能够确认唯一的匹配物理 ID 时才创建。回执中的 `template_id` 保留服务返回的实际模板 ID。",
                ])
            if action == "ListTemplates":
                lines.append("| `prefix` | `str` | 非必填 | 按服务返回的模板名区分大小写筛选。省略或空字符串保留全部匹配项，空页仍可有下一页 |")
            if action == "UpdateApiKey":
                lines.extend(["", "省略所有更新字段时不发请求体。要清空全部来源限制，显式传 `ip_whitelist=[]`、`ip_blacklist=[]` 和 `allowed_vpcs=[]`。"])

            for model in {"CreateSandbox": ["SandboxVolumeMount"], "UpdateSandbox": ["SandboxVolumeMount"],
                          "CreateTemplate": ["TemplateBuildStep"], "UpdateTemplate": ["TemplateBuildStep"]}.get(action, []):
                lines.extend(["", MODEL_NOTES[model]])
            example = f"client.{group}.{method}({args})"
            if method == "list":
                sample = f"pages = {example}\nitems = pages.next_items()\nprint([item.{ROW[group]} for item in items])"
            elif action in {"CreateSandbox", "ConnectSandbox"}:
                sample = f"sb = {example}\nprint(sb.sandbox_id, sb.result.sandbox.state)"
            elif action == "DeleteCustomDomain":
                sample = f"result = {example}"
            else:
                if returns == "OperationSuccessResult":
                    read = 'dict(result)'
                else:
                    read = "result.host, result.port" if action == "AllocateSandboxL4Endpoint" else READ[group]
                sample = f"result = {example}\nprint({read})"
            if action == "CreateCustomDomain":
                sample = 'from pathlib import Path\n\ndomain_name = "*.sandbox.example.com"\ndescription = "sandbox-entry"\n' + sample
            (response,) = [v for k, v in op["responses"].items() if k.startswith("2")]
            schema = response["content"]["application/json"]["schema"]
            lines.extend(return_table(action, returns, schema, writer))
            metadata = "pages.last_metadata" if method == "list" else "sb.result.api_metadata" if action in {"CreateSandbox", "ConnectSandbox"} else "result.api_metadata"
            lines.extend(["", "**调用**", "", "```python", sample, f"print({metadata}.status_code, {metadata}.request_id)", "```"])
            if action in {"ListCustomDomains", "GetMetricData", "GetResourceUsage", "DeleteCustomDomain"}:
                lines.extend(["", "本操作的业务成功码为字符串 `\"200\"`。服务在 HTTP 200 正文中返回其他非空字符串业务码时，会抛出 `CloudApiError`，可读取 `error.status_code`、`error.code` 和 `error.request_id`。", ""])
            if action in REGIONAL_OBSERVATIONS:
                lines.extend(["", "**实际输出**", "", REGIONAL_OBSERVATIONS[action]])
            lines.append("")
    return reference_pages(index, resources)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    for filename, content in render().items():
        path = ROOT / "docs" / filename
        if args.check:
            if not path.exists() or path.read_text() != content:
                raise SystemExit(f"docs/{filename} is out of date")
        else:
            path.write_text(content)
