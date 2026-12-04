"""Render the target control reference from the shipped contract and Python resource declarations."""

from __future__ import annotations

import argparse
import ast
import json
from pathlib import Path
import re


ROOT = Path(__file__).resolve().parents[1]
SPEC = ROOT / "specs/control-2026-12-15.json"
RESOURCES = ROOT / "src/agent_sandbox_sdk/_resources.py"
OUTPUT = ROOT / "docs/control.md"

# Keyword expressions in these examples refer to the user's actual resource IDs and configuration.
EXAMPLES = {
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
    "CreateCustomDomain": "domain=domain, cert_config=cert_config",
    "ListCustomDomains": "max_results=20",
    "GetCustomDomain": "domain=domain",
    "UpdateCustomDomain": "domain=domain, cert_config=cert_config",
    "DeleteCustomDomain": "domain=domain",
    "CreateSandbox": "team_id=team_id, template_id=template_id, timeout=300",
    "ListSandboxes": 'team_id=team_id, state=["running"], max_results=20',
    "GetSandbox": "team_id=team_id, sandbox_id=sandbox_id",
    "UpdateSandbox": "team_id=team_id, sandbox_id=sandbox_id, timeout=420",
    "PauseSandbox": "team_id=team_id, sandbox_id=sandbox_id, memory=True",
    "ConnectSandbox": "team_id=team_id, sandbox_id=sandbox_id, timeout=300",
    "DeleteSandbox": "team_id=team_id, sandbox_id=sandbox_id",
    "AllocateSandboxL4Endpoint": "team_id=team_id, sandbox_id=sandbox_id, internal_port=8080",
    "CreateTemplate": 'team_id=team_id, name="reports", build_config={"image": image}',
    "ListTemplates": "team_id=team_id, max_results=20",
    "GetTemplate": "team_id=team_id, template_id=template_id",
    "UpdateTemplate": 'team_id=team_id, template_id=template_id, qos="default"',
    "DeleteTemplate": "team_id=team_id, template_id=template_id",
    "CreateTemplateCache": "team_id=team_id, template_id=template_id",
    "ListTemplateCache": "team_id=team_id, max_results=20",
    "DescribeTemplateCache": "team_id=team_id, template_id=template_id",
    "DeleteTemplateCache": "team_id=team_id, template_id=template_id",
    "CreateWarmPool": 'team_id=team_id, template_id=template_id, capacity_policy={"min_ready_sandboxes": 1}',
    "ListWarmPools": "team_id=team_id, max_results=20",
    "DescribeWarmPool": "team_id=team_id, template_id=template_id",
    "UpdateWarmPool": 'team_id=team_id, template_id=template_id, capacity_policy={"min_ready_sandboxes": 0}',
    "DeleteWarmPool": "team_id=team_id, template_id=template_id",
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
READ = {
    "ApiKey": "result.api_key.api_key_id", "CustomDomain": "result.custom_domain.domain",
    "Snapshot": "result.snapshot.snapshot_id", "Team": "result.team.name",
    "Template": "result.template.template_id", "TemplateCache": "result.template_cache.status",
    "Volume": "result.volume.volume_id", "WarmPool": "result.warm_pool.capacity_policy",
    "Quota": "result.quota.cpu",
}
ROW = {
    "ApiKey": "api_key_id", "CustomDomain": "domain", "Snapshot": "snapshot_id",
    "Team": "name", "Template": "template_id", "TemplateCache": "status",
    "Volume": "volume_id", "WarmPool": "template_id", "Quota": "tag_value", "Sandbox": "sandbox_id",
}


NOTES = {
    "CreateTeam": "创建成功后从 `result.team.team_id` 取得新 Team ID。`name` 和 `qos` 是此版本的公开名称。",
    "CreateApiKey": "在指定 Team 中创建长期凭据。`allowed_vpcs` 可省略、传 None 或传空列表，三种情况都表示不限制来源 VPC。字段说明明确接受 null，结构化 schema 缺少 nullable 标记。需要取新凭据时读 `result.api_key.api_key_value` 并妥善保存。",
    "UpdateApiKey": "省略所有业务字段时默认不发送 HTTP 实体。单独传 SDK 选项 `empty_body=True` 会发送空 JSON 对象 `{}`，按合同清空全部 IP 与 VPC 来源限制。字段说明明确允许三个来源字段传 None，结构化 schema 缺少相应的 nullable 标记。两个 IP 名单均省略或传 None 时保留原值。任一侧发送数组时，另一侧省略或传 None 会清空该侧。两份非空名单互斥。`allowed_vpcs=None` 保留 VPC 限制，`[]` 清空。请求字段为 `allowedVpcs`。操作说明还出现 `vpcBindings`、`permissionPolicy`、`expectedPolicyVersion`，当前请求模型未定义这三个输入。",
    "ResetApiKey": "重置会替换长期凭据，保留同一 Team 下的 Key ID、IP 名单和来源 VPC 集合。响应中的集合从 `result.api_key.allowed_vpcs` 读取。",
    "ListTeams": "用同一组筛选条件继续下一页。Team 名称是 `items[i].name`，枚举值从 `items[i].qos` 读取。",
    "GetTeamQuota": "从 `result.quota` 读配置、`result.usage` 读已用额度。CPU 单位为 vCPU，内存单位为 MB。",
    "UpdateTeamQuota": "至少传一个配额维度。CPU 按整核、内存按 MB 配置，清除两项时同时传 -1。scaling_cpu_per_minute 接受 -1、0、正整数或 None。-1 清除独占速率并恢复共享账号剩余速率，0 禁止新增 CPU 容量，正整数设置每分钟可新增的独占 vCPU 核数，None 或省略保留原值。",
    "CreateCustomDomain": "写入证书时成对提交 `cert_config.certificate` 与 `cert_config.private_key`。两项都是 PEM 文本，私钥须为与证书匹配的 RSA 私钥，证书须覆盖对应的通配域名。可用 `FileContent.from_path(path, encoding='ascii')` 或 `FileContent.from_base64(data, encoding='ascii')` 转换。",
    "UpdateCustomDomain": "提交的证书配置会整体替换。更换证书时成对提供 PEM 证书和匹配的 RSA 私钥，证书有效性及域名覆盖由服务校验。私钥只用于写入。",
    "CreateSandbox": "从 template_id、template_name、snapshot_id、snapshot_name 中选择一项，snapshot_id 使用 UUID。显式指定正数 timeout 和 idle_timeout 时，idle_timeout 须小于归一化后的 timeout。timeout=0 或省略时由服务确定总时长。metadata 用于用户键。自定义实例 ID 用 sandbox_id，Layer 挂载用 layer_template_mounts。metadata 中的 fc.sandbox.id 和 layerTemplateMounts 会在提交前被拒绝，其他平台保留键由服务检查。命名卷使用本 Team 下的卷名，每个规范化挂载目录只能出现一次。client_token 支持同账号、Team、操作内使用原参数在 24 小时内重试，去重取决于服务部署。绑定数据接口需当前实例的可信 envd 版本、路由及访问令牌。",
    "ListSandboxes": "可见范围由 RAM 权限、Team 和服务留存确定。可返回仍可见的 terminated 记录。状态数组按重复 query 编码，资源标签为一个 JSON query 值。",
    "GetSandbox": "返回 `SandboxInfo`。服务仍保留的终态记录可有 state='terminated'；不可见或已清除的实例可返回 404。",
    "UpdateSandbox": "仅限 POP 创建且运行中的实例。timeout、idle_timeout、network、volume_mounts 至少传一项。idle_timeout=None 清除空闲时长，同次提交两个数值时，idle_timeout 须小于归一化后的 timeout。只传一个计时器时，由服务结合当前设置校验。network 整组替换。volume_mounts 是完整目标列表，规范化目录不能重复，已有挂载和顺序须保留，只能在末尾追加。",
    "PauseSandbox": "可用于新 POP 及已有 E2B 来源。memory=False 表示仅保留文件系统，需模板和部署支持。",
    "ConnectSandbox": "可连接两种来源。已运行和本次恢复均可返回 200。省略 timeout 时默认 300 秒，续期只延长；memory=False 请求冷启动。连接后用新令牌重新绑定。",
    "AllocateSandboxL4Endpoint": "protocol 只接受 TCP，大小写均可，省略时默认为 tcp。管理端口 49983 禁止映射。实例须运行中且创建时已配置入站端口转发 VPC。返回的 host、port 是直连地址。",
    "CreateTemplate": "普通二代和 Layer 分支各有约束。两者都需要 name、build_config.image。普通分支无 qos；Layer 须显式 template_type='layer'、支持的构建字段为 image/vpc_config/registry_config，runtime_config 和 qos 只可省略或传 None。普通模板也可传 client.Template().from_image(...) 生成的配方作为 build_config。创建受理后从 result.template.status 读取构建状态。幂等 token 的 24 小时窗口依赖后端支持。",
    "ListTemplates": "返回授权范围内的二代普通模板及 Layer；单个条目的 status 表示读取该条目时的构建状态。",
    "UpdateTemplate": "只可更新二代普通模板。qos 须单独提交。配置对象递归合并，省略保留，允许 None 的字段清除覆盖，数组整体替换。构建受理后查 result.template.status；构建成功后新配置才对新实例生效。",
    "CreateSnapshot": "源实例须由新 POP 入口创建。snapshot_retention 的单位为秒，省略沿用服务保留策略。幂等 token 和快照保留都需后端支持。",
    "ListSnapshots": "分页查询限定账号、Team 和筛选条件，游标仅在原查询内续用。根字段为 snapshots、nextToken、maxResults；HTTP 请求 ID 可从 pages.last_metadata 读取。",
    "CreateVolume": "需要且仅能选择一种存储配置。role 用于 OSS、Agentic Bucket 或 AgenticFS；vpc_config 用于 AgenticFS 或 JuiceFS。挂载时使用卷名称。",
    "UpdateVolume": "仅 AVAILABLE 或 ERROR 状态可更新。role、vpc_config 省略表示保留，显式 None 可清除。提供 VPC 或存储对象会整体替换该对象。",
    "DeleteWarmPool": "HTTP 202 表示已受理。按 Retry-After 等待，在同一账号、Team、权限下读取该预热池；404 WarmPoolNotFound 表示清理完成。",
    "DescribeWarmPool": "在详情中读取 ready、target_capacity、current_error 等运行数据；列表仅返回配置摘要。",
}

MODEL_NOTES = {
    "CertConfig": "写入或更换证书时成对提交 certificate 和 private_key。后者为与证书匹配的 PEM 编码 RSA 私钥，只用于写入。",
    "CreateLayerTemplateBuildConfig": "registry_config.auth_config 可省略或传空字典。提供仓库认证时须同时填写 user_name 和 password。",
    "OAuthConfiguration": "user_assertion_ref 与 user_id 互斥。authorization_state 与 callback_url 成对提供，callback_url 使用 URI。凭据归属及可访问范围由服务校验。",
    "SandboxVolumeMount": "name 是当前 Team 下的卷名。path 使用规范化绝对路径，同一请求可多次绑定同一卷，每个目录只能出现一次。根目录、系统目录和隐藏目录禁止挂载，服务还会校验现有绑定和卷身份配置。",
    "TemplateBuildStep": (
        "各步骤按数组顺序执行，args 的每一项都是字符串且不含 NUL。非空步骤仅适用于 linux-amd64，服务归一化后的 steps JSON 上限为 16 KiB。\n\n"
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
    if "$ref" in schema:
        kind = ref_name(schema)
    elif schema.get("enum"):
        kind = " / ".join(repr(v) for v in schema["enum"])
    elif "allOf" in schema:
        kind = " & ".join(shape_type(v, definitions) for v in schema["allOf"] if "$ref" in v or v.get("type") != "object" or v.get("properties")) or "dict"
    elif "oneOf" in schema and not schema.get("properties") and all("$ref" in x for x in schema["oneOf"]):
        kind = " / ".join(shape_type(v, definitions) for v in schema["oneOf"])
    elif schema.get("type") == "array":
        kind = "list[" + shape_type(schema.get("items", {}), definitions) + "]"
    elif schema.get("type") == "object" or "properties" in schema:
        kind = "dict"
        if isinstance(schema.get("additionalProperties"), dict):
            kind = "dict[str, " + shape_type(schema["additionalProperties"], definitions) + "]"
    else:
        kind = {"string": "str", "integer": "int", "number": "int 或 float", "boolean": "bool"}.get(schema.get("type"), "JSON")
    return kind + (" / None" if accepts_null(schema, definitions) and "None" not in kind.split(" / ") else "")


def rules(schema):
    labels = {"default":"服务默认", "minimum":"≥", "maximum":"≤", "minLength":"最少字符",
              "maxLength":"最多字符", "minItems":"最少项", "maxItems":"最多项", "minProperties":"最少字段",
              "maxProperties":"最多字段", "pattern":"正则", "format":"格式"}
    values = [f"{label} `{str(schema[k]).replace('|', '&#124;')}`" for k, label in labels.items() if k in schema]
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


def parameter_rows(schema, definitions, prefix=""):
    schema = resolved(schema, definitions)
    for wire, value in schema.get("properties", {}).items():
        key = prefix + snake(wire)
        requirement = "必填" if wire in schema.get("required", []) else "可省"
        if value.get("writeOnly"):
            requirement += "，仅输入"
        if value.get("readOnly"):
            requirement += "，仅读取"
        kind = shape_type(value, definitions)
        if schema is definitions.get("CreateApiKeyInput") and wire in NULL_INPUTS["CreateApiKey"]:
            kind += " / None"
        if schema is definitions.get("UpdateApiKeyInput") and wire in NULL_INPUTS["UpdateApiKey"]:
            kind += " / None"
        yield key, wire, kind, requirement, rules(value)
        inline = value.get("items", {}) if value.get("type") == "array" else value
        if inline.get("properties"):
            yield from parameter_rows(inline, definitions, key + ("[]." if inline is not value else "."))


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
        if "content" in param or shape.get("x-cloudspec-parseType") == "json" or param.get("x-cloudspec-parseType") == "json":
            code = ("" if code == "—" else code + "，") + "单个 JSON query 值"
        elif shape.get("type") == "array":
            code = ("" if code == "—" else code + "，") + "重复同名 query"
        parameters[wire] = (snake(wire), wire, location, shape_type(shape, definitions), "必填" if param.get("required") or location == "path" else "可省", code)
        items = shape.get("items", {})
        if location == "query" and items.get("properties"):
            for child, child_wire, typ, condition, limits in parameter_rows(items, definitions, snake(wire) + "[]."):
                parameters[child] = (child, child_wire, "query JSON 数组项", typ, condition, limits)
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
        presence = "必填" if all(require) else "可省"
        if len(declared) != len(branches):
            presence = "仅适用于 " + "、".join(branch_name(b) for b in declared) + "，" + presence
        elif any(require) and not all(require):
            presence = "，".join(branch_name(b) + ("必填" if r else "可省") for b, r in zip(declared, require))
        types = " / ".join(dict.fromkeys(shape_type(shape, definitions) for shape in shapes))
        limits = [rules(shape) for shape in shapes]
        limit = limits[0]
        if len(set(limits)) > 1:
            limit = "，".join(branch_name(b) + " " + rule for b, rule in zip(declared, limits) if rule != "—")
        parameters[wire] = (snake(wire), wire, "JSON", types, presence, limit)
    return list(parameters.values())


def used_schemas(value):
    if isinstance(value, list):
        for item in value:
            yield from used_schemas(item)
    if isinstance(value, dict):
        if value.get("$ref", "").startswith("#/components/schemas/"):
            yield ref_name(value)
        for item in value.values():
            yield from used_schemas(item)


def field_table(rows):
    return [
        "| Python 字段 | wire 字段 | 类型或子结构 | 出现条件 | 约束 |",
        "| --- | --- | --- | --- | --- |",
        *[f"| `{key}` | `{wire}` | `{kind}` | {condition} | {limits} |"
          for key, wire, kind, condition, limits in rows],
    ]


def render():
    spec = json.loads(SPEC.read_text())
    components, methods = spec["components"], method_map()
    definitions = components["schemas"]
    operations = {}
    for path, path_item in spec["paths"].items():
        for verb, op in path_item.items():
            if isinstance(op, dict) and "operationId" in op and op.get("x-sandbox-sdk-expose", True):
                operations[op["operationId"]] = (verb.upper(), path, path_item, op)
    if set(methods) != set(operations):
        raise ValueError("Public SDK and contract operation sets differ")
    lines = ["""# 0.0.1 控制方法、参数与返回值

此页适用于安装包 `agent-sandbox-python-sdk==0.0.1`、POP API 版本 `2026-12-15`。下表由公开合同和 SDK 声明生成，示例中的 `print` 展示成功后如何取值。表中写的是声明的返回结构。2026-12-04 杭州端点使用已通过旧版认证的 RAM 身份，对下列附实际输出的只读方法返回 `400 InvalidVersion`。示例的 `team_id` 来自同一账号旧版可见的真实 Team。写入部分展示合同与调用代码，正向云端输出有待可用部署。

```python
import os

from agent_sandbox_sdk import AgentSandbox

client = AgentSandbox(endpoint=os.environ["SANDBOX_POP_ENDPOINT"])
```

将示例中的 `team_id`、`sandbox_id`、`api_key_id`、`volume_id`、`snapshot_id`、`template_id` 换为自己有权操作的真实 ID。`image` 为可用镜像地址，`domain` 为自己的域名，`role_arn` 为卷挂载角色，`oss_volume_config` 为存储配置，`cpu_limit` 和 `memory_limit_mb` 为要提交的实际配额。`cert_config` 更换证书时填写 PEM 文本 `certificate` 与 `private_key`，可另填证书名称 `cert_name`。删除、停用、重置、暂停及配置更新会改变对应资源。

同步入口从 `client.资源` 取用。异步入口用 `client.Async资源`，如 `await client.AsyncTeam.get_info(team_id=team_id)`。`list` 在同步和异步两种模式下立即返回分页器；访问下一页分别用 `pages.next_items()`、`await pages.next_items()`。当前页是 `pages.last_result`，HTTP 元数据是 `pages.last_metadata`。所有控制方法均支持仅限关键字的 `request_timeout: float | None`（单次 HTTP 请求超时秒数）及 `api_headers: dict[str, str] | None`（额外请求头）。省略时继承客户端配置。

整数字段传 Python `int`，例如 `max_results=1`。标记为 `int32` 或 `int64` 的字段还受相应有符号整数范围限制。模板与配额的 `cpu` 接受单精度浮点数范围内的整核数值。通过快照 ID 创建 Sandbox 时，`snapshot_id` 使用带连字符的 UUID。OAuth 回调 `callback_url` 接受绝对 URI，包括 `myapp:/oauth/callback`。

服务错误抛出 `CloudApiError`。从 `exc.headers.get("retry-after")` 读取服务提供的等待时间，HTTP 头以小写键和字符串值返回。预热池删除返回 202 时，从 `result.api_metadata.headers` 获取 `retry-after` 和进度路径 `location`。可用原 Team 和模板 ID 调用 `WarmPool.get_info` 查询。三个创建操作的 `client_token` 由调用方在首次请求时提供，重试同一业务请求时保持原值。SDK 不自动重放不确定的写入。

参数表中 JSON 表示请求体根字段，嵌套输入使用 Python 蛇形键，SDK 将其编码成列出的 wire 名。业务字典如 `metadata`、`env_vars` 的自定义键保持原样。服务默认值在省略参数后生效。账号权限、资源归属、运行状态和现有配置由目标服务校验。模型名在本页末尾的字段字典展开。服务可省略的输出字段由 `UNSET` 表示。不要记录 `api_key_value`、`access_token`、`traffic_access_token` 或私钥。"""]
    used = set()
    groups = ["Team", "ApiKey", "Quota", "Sandbox", "Template", "Snapshot", "Volume", "TemplateCache", "WarmPool", "CustomDomain"]
    for resource in groups:
        lines.extend(["", f"## {resource}"])
        for action, args in EXAMPLES.items():
            group, method, returns = methods[action]
            if group != resource:
                continue
            verb, path, path_item, op = operations[action]
            used.update(used_schemas(op))
            responses = [(code, data) for code, data in op["responses"].items() if code.startswith("2")]
            statuses = "、".join(code for code, _ in responses)
            lines.extend(["", f"### `{group}.{method}`", "", f"`{action}` · `{verb} {path}` · 成功 HTTP {statuses}。", ""])
            example = f"client.{group}.{method}({args})"
            if method == "list":
                sample = f"pages = {example}\nitems = pages.next_items()\nprint([item.{ROW[group]} for item in items])"
            elif action in {"CreateSandbox", "ConnectSandbox"}:
                sample = f"sb = {example}\nprint(sb.sandbox_id, sb.result.sandbox.state)"
                returns = "Sandbox"
            else:
                if action.startswith("Delete") or action == "PauseSandbox":
                    read = "result.request_id"
                elif "Sandbox" in action:
                    read = "result.host, result.port" if action == "AllocateSandboxL4Endpoint" else "result.sandbox_id, result.state"
                else:
                    read = READ[group]
                sample = f"result = {example}\nprint({read})"
            lines.extend(["```python", sample, "```", "", f"**Python 返回**　`{returns}`。"])
            for _, response in responses:
                schema = response.get("content", {}).get("application/json", {}).get("schema", {})
                data = resolved(schema, definitions)
                ret = ", ".join(f"{wire}: {shape_type(value, definitions)}" for wire, value in data.get("properties", {}).items())
                lines.append(f"**HTTP JSON 根字段**　`{ret}`。" if ret else "**HTTP 响应体**　合同未定义 JSON 字段。")
            header_status = {}
            for status, response in op["responses"].items():
                if "$ref" in response:
                    response = components["responses"][ref_name(response)]
                for name in response.get("headers", {}):
                    header_status.setdefault(name, []).append(status)
            if header_status:
                detail = "，".join(f"`{name}`（HTTP {' / '.join(codes)}）" for name, codes in header_status.items())
                lines.append(f"**声明的响应头**　{detail}。")
            lines.extend(["", "| Python 参数 | wire 字段 | 位置 | 类型或子结构 | 传参 | 约束或编码 |", "| --- | --- | --- | --- | --- | --- |"])
            for name, wire, location, typ, required, limits in root_parameters(path_item, op, components):
                if wire in NULL_INPUTS.get(action, set()) and "None" not in typ:
                    typ += " / None"
                lines.append(f"| `{name}` | `{wire}` | {location} | `{typ}` | {required} | {limits} |")
            if action == "UpdateApiKey":
                lines.append("| `empty_body` | — | SDK 选项 | `bool` | 可省 | 默认 False，True 发送空 JSON 实体 |")
            if action in NOTES:
                lines.extend(["", NOTES[action]])
            if action.startswith("List") or action in {"GetTeam", "GetTeamQuota"}:
                team_required = any(row[0] == "team_id" and row[4] == "必填"
                                    for row in root_parameters(path_item, op, components))
                if action.startswith("List"):
                    probe = ("team_id=team_id, " if team_required else "") + "max_results=1"
                    read_call = f"client.{group}.{method}({probe}).next_items()"
                else:
                    read_call = f"client.{group}.{method}(team_id=team_id)"
                lines.extend(["", "**杭州端点实际运行（2026-12-04）**", "",
                              "```python", "from agent_sandbox_sdk import CloudApiError", "",
                              "try:", "    " + read_call, "except CloudApiError as exc:",
                              "    print((type(exc).__name__, exc.status_code, exc.code))", "```", "",
                              "```text", "('CloudApiError', 400, 'InvalidVersion')", "```"])
    lines.extend(["", "## 嵌套接口字段", "", "这些是 wire 模型及对应的 Python 字段。输入对象按字典传入；输出使用上文的 Python 返回对象访问。表中必填指其父对象已出现时的机器合同。"])
    pending = sorted(used)
    while pending:
        name = pending.pop()
        more = set(used_schemas(definitions[name])) - used
        used.update(more)
        pending.extend(more)
    for name in sorted(used):
        schema = definitions[name]
        lines.extend(["", f"### `{name}`", ""])
        rows = list(parameter_rows(schema, definitions))
        if rows:
            lines.extend(field_table(rows))
        else:
            lines.append(f"`{shape_type(schema, definitions)}`。{rules(schema) if rules(schema) != '—' else ''}")
        if name in MODEL_NOTES:
            lines.extend(["", MODEL_NOTES[name]])
    return "\n".join(lines).rstrip() + "\n"


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    rendered = render()
    if args.check:
        if not OUTPUT.exists() or OUTPUT.read_text() != rendered:
            raise SystemExit("docs/control.md is out of date")
    else:
        OUTPUT.write_text(rendered)
