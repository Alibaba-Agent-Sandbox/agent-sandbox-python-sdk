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
    "ApiKey": "result.api_key.api_key_id",
    "Snapshot": "result.snapshot.snapshot_id", "Team": "result.team.team_id, result.team.name",
    "Template": "result.template.template_id, result.template.status.state", "TemplateCache": "result.template_cache.status",
    "Volume": "result.volume.volume_id", "WarmPool": "result.warm_pool.template_id",
    "Quota": "result.quota.cpu",
}
ROW = {
    "ApiKey": "api_key_id", "Snapshot": "snapshot_id",
    "Team": "name", "Template": "template_id", "TemplateCache": "status",
    "Volume": "volume_id", "WarmPool": "template_id", "Quota": "tag_value", "Sandbox": "sandbox_id",
}


NOTES = {
    "CreateApiKey": "用 `result.api_key.api_key_value` 取得并保存新密钥。`allowed_vpcs` 省略、传 `None` 或传 `[]` 都允许从任意 VPC 使用。",
    "UpdateApiKey": "最多填写一份非空 IP 名单。传入 `ip_whitelist` 或 `ip_blacklist` 列表时，另一份未填或传 `None` 的名单会被清空。两份都没有传入列表时沿用原名单。单独更新 VPC 限制时，`allowed_vpcs=None` 保留原值，`allowed_vpcs=[]` 清空。",
    "ResetApiKey": "新密钥在 `result.api_key.api_key_value`。Key ID、IP 名单和允许的 VPC 保持原值。",
    "ListTeams": "每一项的 `name` 是团队名称，`qos` 是套餐。",
    "GetTeamQuota": "`result.quota` 是配额，`result.usage` 是已用量。CPU 单位为 vCPU，内存单位为 MB。",
    "UpdateTeamQuota": "至少传一项。CPU 按整核填写，内存按 MB 填写。要清除这两项配额，同时传 `cpu=-1, memory_size=-1`。\n\n"
                       "`scaling_cpu_per_minute` 指定每分钟可新增的 vCPU 核数。`0` 禁止增加，`-1` 使用账号剩余的共享额度，省略或传 `None` 保留原值。",
    "CreateSandbox": "从 `template_id`、`template_name`、`snapshot_id` 和 `snapshot_name` 中选择一项。快照 ID 使用 UUID，快照名使用 `TeamName/name[:tag]`。\n\n"
                     "`timeout` 是总时长（秒），省略或传 `0` 使用地域默认值，传 1 至 59 按 60 秒计算。`idle_timeout` 是空闲时长（秒），须小于实际总时长。"
                     "自定义实例 ID 填 `sandbox_id`，挂载 Layer 填 `layer_template_mounts`，`metadata` 只放自己的键值。",
    "ListSandboxes": "查询仍可见的已终止实例时，传 `state=[\"terminated\"]`。",
    "GetSandbox": "已终止的实例可能返回 `result.state == \"terminated\"`。实例已清除或在当前 Team 中不可见时会返回 404。",
    "UpdateSandbox": "实例需由新版创建且正在运行。`timeout`、`idle_timeout`、`network` 和 `volume_mounts` 至少设置一项。"
                     "`idle_timeout=None` 取消空闲超时。空闲时长须小于实际总时长，1 至 59 秒的总时长按 60 秒计算。\n\n"
                     "`network` 需传完整的新网络规则。`volume_mounts` 需保留已有挂载及顺序，再把新卷加在末尾。",
    "PauseSandbox": "模板支持时，传 `memory=False` 只保存文件系统。也可暂停升级前创建的二代实例。",
    "ConnectSandbox": "用 `memory=False` 恢复只保存了文件系统的实例。连接时可延长剩余运行时间，也可重连升级前创建的实例。",
    "AllocateSandboxL4Endpoint": "用 `result.host` 和 `result.port` 连接实例内的 TCP 服务。实例须正在运行，且创建时已设置 `ingress_vpc_config`。管理端口 49983 不能映射。",
    "CreateTemplate": "`name` 是 Team 内唯一的模板名，`build_config[\"image\"]` 是镜像地址。普通模板也可用 `client.Template().from_image(image)` 作为 `build_config`。"
                      "创建 Layer 模板时传 `template_type=\"layer\"`，其 `build_config` 接受 `image`、`vpc_config` 和 `registry_config`。",
    "ListTemplates": "每项是一个二代普通模板或 Layer 模板，构建状态在 `item.status.state`。",
    "UpdateTemplate": "只能更新二代普通模板。修改套餐时，单独传 `qos`。修改配置时，只填要改的字段。允许为空的字段传 `None` 恢复默认值，列表需填完整。构建成功后，新建实例才会使用新配置。",
    "CreateSnapshot": "`sandbox_id` 填该团队使用本版接口创建的实例 ID。`snapshot_retention` 填快照保留秒数，省略时使用地域默认值。",
    "CreateVolume": "选择一种存储配置。OSS、Agentic Bucket 和 AgenticFS 使用 `role`，AgenticFS 和 JuiceFS 使用 `vpc_config`。挂载时填写卷名。",
    "UpdateVolume": "卷处于 `AVAILABLE` 或 `ERROR` 时可修改。`role`、`vpc_config` 可单独设置，传 `None` 清除。更新 VPC 或存储配置时，填写该项的完整配置。",
    "DeleteWarmPool": "删除需要时间。用同一 Team 和模板调用 `WarmPool.get_info`，收到 `WarmPoolNotFound` 表示删除完成。"
                      "按 `result.api_metadata.headers.get(\"retry-after\")` 建议的秒数等待，最多查询 30 次。",
    "DescribeWarmPool": "`result.warm_pool.ready` 是已就绪的实例数，`target_capacity` 是目标数量。`current_error` 记录最近的错误。",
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
        "| Python 字段 | 类型或子结构 | 填写条件 | 取值限制 |",
        "| --- | --- | --- | --- |",
        *[f"| `{key}` | `{kind}` | {condition} | {limits} |"
          for key, _, kind, condition, limits in rows],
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
    if set(EXAMPLES) != set(methods) or not methods.keys() <= operations.keys():
        raise ValueError("Every SDK method needs a documented example and an exposed POP operation")
    lines = ["""# 控制方法、参数与返回值

这些方法适用于 Python SDK 0.0.1 候选版。请使用已开放 `2026-12-15` API 的地域。若遇到 `InvalidVersion`，可先用团队列表检查地域支持情况。[检查地域](README.md#判断地域是否提供此版本)

```python
import os

from agent_sandbox_sdk import AgentSandbox

client = AgentSandbox(endpoint=os.environ["SANDBOX_POP_ENDPOINT"])
```

把示例中的资源 ID 和镜像地址 `image` 换成自己的值。创建 OSS 卷时，`oss_volume_config={"bucket_name": "你的存储桶名称", "endpoint": "oss-cn-hangzhou.aliyuncs.com"}`，`role_arn` 是用于挂载的角色 ARN。设置配额时，`cpu_limit` 以 vCPU 为单位，`memory_limit_mb` 以 MB 为单位。

同步调用写作 `client.Team.get_info(...)`，异步写作 `await client.AsyncTeam.get_info(...)`。`list(...)` 直接返回分页器。读取一页用 `pages.next_items()`，异步用 `await pages.next_items()`。用 `pages.has_next` 判断是否继续。

所有方法都接受 `request_timeout`（请求超时秒数）和 `api_headers`（额外请求头）。遇到 `CloudApiError` 可读取 `exc.code`，以及 `exc.headers.get("retry-after")` 给出的建议等待时间。创建超时后先查询资源。如果地域支持用 `client_token` 防止重复创建，可在 24 小时内用原值和相同参数重试。

每个方法下方列出 Python 参数和返回类型。嵌套配置用字典填写，字段见页末。`env_vars` 和 `metadata` 中自定义的键保持原样。返回值为 `UNSET` 表示该字段缺省，`None` 表示该字段为空。"""]
    used = set()
    groups = ["Team", "ApiKey", "Quota", "Sandbox", "Template", "Snapshot", "Volume", "TemplateCache", "WarmPool"]
    for resource in groups:
        lines.extend(["", f"## {resource}"])
        for action, args in EXAMPLES.items():
            group, method, returns = methods[action]
            if group != resource:
                continue
            _, _, path_item, op = operations[action]
            used.update(used_schemas(op))
            lines.extend(["", f"### `{group}.{method}`", ""])
            example = f"client.{group}.{method}({args})"
            if method == "list":
                sample = f"pages = {example}\nitems = pages.next_items()\nprint([item.{ROW[group]} for item in items])"
            elif action in {"CreateSandbox", "ConnectSandbox"}:
                sample = f"sb = {example}\nprint(sb.sandbox_id, sb.result.sandbox.state)"
                returns = "Sandbox"
            else:
                if returns == "OperationSuccessResult":
                    read = 'dict(result)'
                elif "Sandbox" in action:
                    read = "result.host, result.port" if action == "AllocateSandboxL4Endpoint" else "result.sandbox_id, result.state"
                else:
                    read = READ[group]
                sample = f"result = {example}\nprint({read})"
            lines.extend(["```python", sample, "```", "", f"**Python 返回**　`{returns}`。"])
            lines.extend(["", "| Python 参数 | 类型或子结构 | 填写条件 | 取值限制 |", "| --- | --- | --- | --- |"])
            for name, wire, _, typ, required, limits in root_parameters(path_item, op, components):
                if wire in NULL_INPUTS.get(action, set()) and "None" not in typ:
                    typ += " / None"
                lines.append(f"| `{name}` | `{typ}` | {required} | {limits} |")
            if action == "UpdateApiKey":
                lines.append("| `empty_body` | `bool` | 可省 | 单独传 True 清空全部 IP 和 VPC 来源限制 |")
            if action in NOTES:
                lines.extend(["", NOTES[action]])
    lines.extend(["", "## 嵌套字段", "", "输入示例中的配置按字典填写，返回对象用属性读取。表中必填表示使用这项配置时需要提供该字段。"])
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
