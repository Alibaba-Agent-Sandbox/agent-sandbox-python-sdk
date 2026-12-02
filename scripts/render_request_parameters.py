"""Render self-contained request tables from pinned schemas and model mappings.

Documentation only: no SDK imports, source mutations or service requests.
"""

from __future__ import annotations

import ast
import json
import re


def cell(value):
    return str(value).replace("|", "\\|").replace("\n", " ")


def resolve(schema, schemas, trail=()):
    """Resolve references/allOf without merging conditional branch fields."""
    result = {}
    if "$ref" in schema:
        name = schema["$ref"].rsplit("/", 1)[-1]
        if name not in trail:
            result.update(resolve(schemas[name], schemas, trail + (name,)))
    for part in schema.get("allOf", []):
        child = resolve(part, schemas, trail)
        result = merge(result, child)
    return merge(result, {k: v for k, v in schema.items() if k not in {"$ref", "allOf"}})


def merge(base, override):
    result = {**base, **override}
    if "properties" in base or "properties" in override:
        result["properties"] = {**base.get("properties", {}), **override.get("properties", {})}
    required = [value for rule in (base, override) for value in rule.get("required", [])] if all(
        isinstance(rule.get("required", []), list) for rule in (base, override)) else None
    if required:
        result["required"] = list(dict.fromkeys(required))
    return result


def render_client_arguments(variants, parameters, snake):
    """Document actual Client argument names without normalizing tmp_req."""
    paths = {snake(p["name"]): p["name"] for p in parameters if p["in"] == "path"}
    grouped = {}
    for variant in variants:
        node = ast.parse("def f(" + variant["arguments"] + "): pass").body[0]
        args = node.args.posonlyargs + node.args.args
        defaults = [None] * (len(args) - len(node.args.defaults)) + list(node.args.defaults)
        label = ("with_options" if "with_options" in variant["name"] else "普通") + ("异步" if variant["async"] else "同步")
        for arg, default in zip(args, defaults):
            if arg.arg == "self":
                continue
            typ = ast.unparse(arg.annotation) if arg.annotation else "上游未标注"
            default_text = ast.unparse(default) if default is not None else "必传，无默认值"
            if arg.arg in paths:
                meaning = f"path {paths[arg.arg]}；由 Client 编码后代入 URL，不放入 Request"
            elif arg.arg == "headers":
                meaning = "HTTP Header 字符串映射；无额外 Header 时传 {}，不作为 JSON 字段"
            elif arg.arg == "runtime":
                meaning = "官方 RuntimeOptions；本次控制调用的超时、代理和重试等设置，不作为业务字段"
            elif arg.arg in {"request", "tmp_req"}:
                meaning = "本操作类型化 Request 对象；其 query/body 字段见下表"
                if arg.arg == "tmp_req":
                    meaning += "；关键字调用须使用 tmp_req，不能改为 request"
            else:
                raise ValueError(f"Unknown Client argument: {variant['name']}.{arg.arg}")
            grouped.setdefault((arg.arg, typ, default_text, meaning), []).append(label)
    lines = ["Client 调用参数（按变体）：", "",
             "| 适用变体 | Python 形参 | 类型 | SDK 默认值 | 位置与含义 |",
             "| --- | --- | --- | --- | --- |"]
    for (name, typ, default, meaning), labels in grouped.items():
        lines.append(f"| {'、'.join(dict.fromkeys(labels))} | `{name}` | `{cell(typ)}` | `{default}` | {cell(meaning)} |")
    return lines + ["", "普通调用内部创建空 headers 与 RuntimeOptions()；with_options 的这两个形参在签名中均无默认值。下面的 request 仅表示调用方持有的局部变量，不能据此改写各变体的真实形参名。", ""]


def render_parameters(parameters, schemas, models, request_name, snake, *, target=False,
                      renames=None):
    """Keep wire paths, actual Python names/types and local constraints together."""
    renames = renames or {}
    by_name = {model["name"]: {f["wire"]: f for f in model["fields"]} for model in models}
    body_owner = "目标 POP 模型（待生成）" if target else "本操作的 POP Request 模型"
    lines = ["参数位置、数据结构与 API 约束（含嵌套字段）：", "",
             f"路径参数属于 Client；query 字段和 body 属性属于 Request。$ 表示 HTTP JSON 根，线上不额外套 body 键；request.body 是{body_owner}的请求体属性。[]、{{key}} 表示数组元素和映射值。嵌套必填仅在父对象存在时适用；构造默认 None 不等于服务端默认值或允许 JSON null。", "",
             "| wire 参数/字段路径 | Python 参数/属性路径 | 位置 | Python 类型/结构 | SDK 默认值 | API 约束/编码 |",
             "| --- | --- | --- | --- | --- | --- |"]

    def type_for(shape):
        if "$ref" in shape:
            name = shape["$ref"].rsplit("/", 1)[-1]
            return ("" if target else "main_models.") + renames.get(name, name)
        effective = resolve(shape, schemas)
        kind = effective.get("type")
        if kind == "array":
            return "List[" + type_for(effective.get("items", {})) + "]"
        if kind == "object":
            extra = effective.get("additionalProperties")
            return "Dict[str, " + (type_for(extra) if isinstance(extra, dict) else "Any") + "]"
        return {"string": "str", "integer": "int", "number": "float", "boolean": "bool"}.get(kind, "Any")

    def owner_for(typ, shape):
        if "$ref" in shape:
            name = shape["$ref"].rsplit("/", 1)[-1]
            name = renames.get(name, name)
            if name in by_name:
                return name
        return next((name for name in re.findall(r"\b[A-Za-z_]\w*\b", typ) if name in by_name), "")

    def rules(shape, required, nested):
        effective = resolve(shape, schemas)
        parts = ["实际提供的元素/映射值须符合约束" if required is None else
                 "必填（父对象存在时）" if nested and required else "必填" if required else
                 "非单独必填，仍受父对象约束" if target and nested else "可省略" if target else
                 "非必填（schema required=false）" if effective.get("required") is False else "schema 未声明 required"]
        parts.append("允许 null" if effective.get("nullable") is True else
                     "不接受 null" if target or effective.get("nullable") is False else "schema 未声明 nullable")
        keys = ("format", "enum", "default", "minimum", "maximum", "exclusiveMinimum",
                "exclusiveMaximum", "multipleOf", "minLength", "maxLength", "pattern",
                "minItems", "maxItems", "uniqueItems", "minProperties", "maxProperties",
                "additionalProperties", "readOnly", "writeOnly", "oneOf", "anyOf", "not")
        constraints = {key: effective[key] for key in keys if key in effective}
        if isinstance(effective.get("required"), list) and effective["required"]:
            constraints["required"] = effective["required"]
        if constraints:
            parts.append(json.dumps(constraints, ensure_ascii=False, separators=(",", ":")))
        descriptions = list(dict.fromkeys(value.strip() for value in
                            (shape.get("description", ""), effective.get("description", "")) if value.strip()))
        return "；".join(parts + descriptions)

    def visit(shape, wire, python, location, typ, required=False, nested=False,
              condition="", trail=(), extra="", sdk_default="None"):
        effective = resolve(shape, schemas)
        details = "；".join(x for x in (condition, rules(shape, required, nested), extra) if x)
        lines.append(f"| `{cell(wire)}` | `{cell(python)}` | {location} | `{cell(typ)}` | `{cell(sdk_default)}` | {cell(details)} |")
        reference = shape.get("$ref")
        if reference and reference in trail:
            return
        trail = trail + ((reference,) if reference else ())
        owner = owner_for(typ, shape)
        for name, child in effective.get("properties", {}).items():
            field = by_name.get(owner, {}).get(name)
            if owner and field is None:
                raise ValueError(f"Missing Python model mapping: {owner}.{name}")
            pyname = field["python"] if field else snake(name)
            child_type = field["type"] if field else type_for(child)
            mandatory = (name in effective.get("required", []) if isinstance(effective.get("required"), list)
                         else False) or child.get("required") is True
            visit(child, wire + "." + name, python + "." + pyname, location, child_type,
                  mandatory, True, condition, trail, sdk_default=field.get("default", "None") if field else "None")
        if effective.get("type") == "array":
            child = effective.get("items", {})
            item_type = typ[5:-1] if typ.startswith("List[") else type_for(child)
            visit(child, wire + "[]", python + "[]", location, item_type, None, True,
                  condition, trail, "每个数组元素均须符合本行约束", sdk_default="—（元素）")
        additional = effective.get("additionalProperties")
        if isinstance(additional, dict):
            value_type = typ[10:-1] if typ.startswith("Dict[str, ") else type_for(additional)
            visit(additional, wire + "{key}", python + "{key}", location, value_type,
                  None, True, condition, trail, "映射中实际提供的每个值均须符合本行约束", sdk_default="—（映射值）")
        for keyword in ("oneOf", "anyOf"):
            for index, branch in enumerate(effective.get(keyword, []), 1):
                branch_label = f"仅 {keyword} 分支 {index}" + (f"（{branch['title']}）" if branch.get("title") else "")
                branch_required = branch.get("required", [])
                for name, child in branch.get("properties", {}).items():
                    field = by_name.get(owner, {}).get(name)
                    base = effective.get("properties", {}).get(name, {})
                    # Branch references select their own model; constraints-only
                    # overrides keep the base scalar type without weakening them.
                    if not any(key in child for key in ("$ref", "type", "allOf")):
                        child = {**base, **child}
                    child_type = type_for(child) if "$ref" in child else field["type"] if field else type_for(child)
                    base_required = effective.get("required", [])
                    mandatory = name in branch_required or (isinstance(base_required, list) and name in base_required)
                    visit(child, wire + "." + name, python + "." + (field["python"] if field else snake(name)),
                          location, child_type, mandatory, True,
                          "；".join(x for x in (condition, branch_label) if x), trail,
                          sdk_default=field.get("default", "None") if field else "None")

    for parameter in parameters:
        shape = parameter.get("schema") or parameter.get("content", {}).get("application/json", {}).get("schema", {})
        wire, location = parameter["name"], parameter["in"]
        field = by_name.get(request_name, {}).get(wire) if location != "path" else None
        typ = field["type"] if field else type_for(shape)
        notes = []
        if "allowEmptyValue" in parameter:
            notes.append(f"allowEmptyValue={str(parameter['allowEmptyValue']).lower()}（不等于 nullable）")
        if location == "body":
            notes.append(f"元数据参数名 {wire}；application/json；Client 将 request.{field['python'] if field else snake(wire)} 序列化为 JSON 根")
        if location == "query":
            if parameter.get("style") == "json" or "content" in parameter:
                notes.append("由 Client 将整个值编码为单个 JSON query 参数后作 URL 编码；调用方按 Python 类型传入；嵌套行不是独立查询参数")
            elif target and shape.get("type") == "array":
                notes.append(f"style={parameter.get('style', 'form')}；explode={str(parameter.get('explode', True)).lower()}；按该规则序列化整个数组")
            else:
                notes.append("普通 query 参数，作 URL 编码")
        elif parameter.get("style"):
            notes.append("style=" + parameter["style"])
        python = field["python"] if field else snake(wire)
        if location != "path":
            python = "request." + python
        visit(shape, "$" if location == "body" else wire, python, location, typ,
              location == "path" or parameter.get("required") is True or shape.get("required") is True,
              extra="；".join(notes),
              sdk_default="必传，无默认值" if location == "path" else field.get("default", "None") if field else "None")
    if not parameters:
        lines.append("| — | — | — | — | — | 无业务参数；空 Request，不发送请求体。 |")
    return lines + [""]
