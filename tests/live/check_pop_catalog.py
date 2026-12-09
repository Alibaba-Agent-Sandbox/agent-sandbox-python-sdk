"""Compare a downloaded Alibaba Cloud Sandbox 2026-08-20 API catalog with this preview wheel."""

import argparse
import csv
import hashlib
import json
from pathlib import Path

from agent_sandbox_sdk import AgentSandbox
from agent_sandbox_sdk._native_schema import OPERATIONS


# The service catalog includes operations outside the preview SDK.
NATIVE_ONLY = {
    "ChangeResourceGroup", "GetMetricData", "GetResourceUsage", "CreateCustomDomain",
    "GetCustomDomain", "ListCustomDomains", "UpdateCustomDomain", "DeleteCustomDomain",
    "CreateTemplateCache", "DescribeTemplateCache", "ListTemplateCache", "DeleteTemplateCache",
    "CreateWarmPool", "DescribeWarmPool", "ListWarmPools", "UpdateWarmPool", "DeleteWarmPool",
}
ROUTES = Path(__file__).resolve().parents[1] / "fixtures" / "control_routes.tsv"


def main(catalog: Path) -> int:
    raw = catalog.read_bytes()
    native = set(json.loads(raw)["apis"])
    with ROUTES.open(encoding="utf-8") as stream:
        bindings = {row["action"]: row["resource_method"] for row in csv.DictReader(stream, delimiter="\t")
                    if row["service"] == "native"}
    client = AgentSandbox(endpoint="sandbox.cn-hangzhou.aliyuncs.com")
    missing_bindings = []
    for action, path in bindings.items():
        resource, method = path.split(".")
        if any(not callable(getattr(getattr(client, prefix + resource, None), method, None))
               for prefix in ("", "Async")):
            missing_bindings.append(action)
    report = {
        "catalog_sha256": hashlib.sha256(raw).hexdigest(),
        "catalog_operations": len(native),
        "sdk_operations": len(bindings),
        "native_only": sorted(NATIVE_ONLY),
        "excluded_but_exposed": sorted(bindings.keys() & NATIVE_ONLY),
        "unaccounted_operations": sorted(native - bindings.keys() - NATIVE_ONLY),
        "removed_from_catalog": sorted((bindings.keys() | NATIVE_ONLY) - native),
        "runtime_mapping_differences": sorted(set(OPERATIONS) ^ bindings.keys()),
        "missing_public_methods": sorted(missing_bindings),
    }
    print(json.dumps(report, indent=2))
    return int(any(report[k] for k in ("excluded_but_exposed", "unaccounted_operations", "removed_from_catalog",
                                        "runtime_mapping_differences", "missing_public_methods")))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("catalog", type=Path, help="api-docs.json from the Sandbox 2026-08-20 OpenAPI catalog")
    raise SystemExit(main(parser.parse_args().catalog))
