"""Extract the public protocol from the supplied OpenAPI without publishing service internals."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path


VERSION = "2026-12-15"
DESTINATION = Path(__file__).resolve().parents[1] / f"specs/control-{VERSION}.json"
OMITTED_RESOURCES = {
    "TemplateCache", "WarmPool", "Team", "ApiKey", "Quota", "ResourceGroup", "ResourceTag", "Metric",
}
SCHEMA_SCALARS = {
    "$ref", "type", "format", "enum", "nullable", "default", "minimum", "maximum",
    "exclusiveMinimum", "exclusiveMaximum", "multipleOf", "minLength", "maxLength",
    "pattern", "minItems", "maxItems", "uniqueItems", "minProperties", "maxProperties",
    "readOnly", "writeOnly", "required",
}


def schema(shape):
    """Keep validation keywords and property names. Descriptions/examples can carry internal data."""
    result = {key: value for key, value in shape.items() if key in SCHEMA_SCALARS}
    if "properties" in shape:
        result["properties"] = {k: schema(v) for k, v in shape["properties"].items()}
    for key in ("items", "not", "additionalProperties"):
        if key in shape:
            value = shape[key]
            result[key] = schema(value) if isinstance(value, dict) else value
    for key in ("allOf", "oneOf", "anyOf"):
        if key in shape:
            result[key] = [schema(branch) for branch in shape[key]]
    return result


def parameter(field):
    if "$ref" in field:
        return {"$ref": field["$ref"]}
    result = {k: v for k, v in field.items() if k in ("name", "in", "required", "style", "explode")}
    if "content" in field:
        result["content"] = json_content(field)
    else:
        result["schema"] = schema(field["schema"])
    if field.get("x-cloudspec-parseType", field.get("schema", {}).get("x-cloudspec-parseType")) == "json":
        result["x-cloudspec-parseType"] = "json"
    return result


def json_content(container):
    return {kind: {"schema": schema(media["schema"])} for kind, media in container.get("content", {}).items()}


def response_header(header):
    if "$ref" in header:
        return {"$ref": header["$ref"]}
    result = {key: header[key] for key in ("required", "deprecated", "style", "explode") if key in header}
    if "schema" in header:
        result["schema"] = schema(header["schema"])
    if "content" in header:
        result["content"] = json_content(header)
    return result


def public_response(response, description):
    if "$ref" in response:
        return {"$ref": response["$ref"]}
    result = {"description": description, "content": json_content(response)}
    if "headers" in response:
        result["headers"] = {name: response_header(header) for name, header in response["headers"].items()}
    return result


def referenced_schemas(root, schemas):
    """Follow schema references, including references from one schema to another."""
    names = set()
    pending = [root]
    while pending:
        node = pending.pop()
        if isinstance(node, list):
            pending.extend(node)
        elif isinstance(node, dict):
            pending.extend(node.values())
            ref = node.get("$ref", "")
            if ref.startswith("#/components/schemas/"):
                name = ref.split("/")[3]
                if name not in names:
                    names.add(name)
                    pending.append(schemas[name])
    return names


def project(source):
    doc = json.loads(source)
    paths = {}
    omitted = []
    for path, methods in doc["paths"].items():
        projected = {}
        for method, operation in methods.items():
            if method == "parameters":
                projected[method] = [parameter(item) for item in operation]
                continue
            if OMITTED_RESOURCES.intersection(operation["tags"]):
                omitted.append(operation)
                continue
            item = {k: operation[k] for k in ("operationId", "tags", "security")}
            if "x-sandbox-sdk-expose" in operation:
                item["x-sandbox-sdk-expose"] = operation["x-sandbox-sdk-expose"]
            if "parameters" in operation:
                item["parameters"] = [parameter(field) for field in operation["parameters"]]
            if "requestBody" in operation:
                body = operation["requestBody"]
                item["requestBody"] = {"content": json_content(body)}
                if "required" in body:
                    item["requestBody"]["required"] = body["required"]
            item["responses"] = {status: public_response(response, "Response")
                                 for status, response in operation["responses"].items()}
            projected[method] = item
        if projected.keys() - {"parameters"}:
            paths[path] = projected
        elif "parameters" in methods:
            omitted.append(methods["parameters"])
    components = doc["components"]
    schemas = components["schemas"]
    candidates = referenced_schemas(omitted, schemas)
    # Keep shared schemas and pre-existing standalone components of the supplied contract.
    retained_roots = [paths, {k: v for k, v in components.items() if k != "schemas"},
                      {k: v for k, v in schemas.items() if k not in candidates}]
    removed_schemas = candidates - referenced_schemas(retained_roots, schemas)
    return {
        "openapi": doc["openapi"],
        "info": {"title": doc["info"]["title"], "version": doc["info"]["version"]},
        "x-source-sha256": hashlib.sha256(source).hexdigest(),
        "paths": paths,
        "components": {
            "parameters": {k: parameter(v) for k, v in components["parameters"].items()},
            "responses": {k: public_response(v, "Error") for k, v in components["responses"].items()},
            **({"headers": {k: response_header(v) for k, v in components["headers"].items()}}
               if "headers" in components else {}),
            "securitySchemes": {k: {field: v[field] for field in ("type", "name", "in")}
                                for k, v in components["securitySchemes"].items()},
            "schemas": {k: schema(v) for k, v in schemas.items() if k not in removed_schemas},
        },
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, help="Original OpenAPI JSON supplied for this release.")
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    projected = project(args.source.read_bytes())
    if projected["info"]["version"] != VERSION:
        raise SystemExit(f"Source version must be {VERSION} for this projection")
    content = json.dumps(projected, ensure_ascii=False, indent=2) + "\n"
    if args.check:
        if DESTINATION.read_text(encoding="utf-8") != content:
            raise SystemExit("Public contract projection differs from supplied source")
    else:
        DESTINATION.write_text(content, encoding="utf-8")
    print(f"{projected['info']['version']} {projected['x-source-sha256']}")


if __name__ == "__main__":
    main()
