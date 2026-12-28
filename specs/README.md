# Control and runtime contracts

The [versioned control contract](control-2026-12-15.json) projects 48 operations from the supplied original (SHA-256 `975a5c6fc57a4cb2681defcb11b06ea3768c1d6189b1ac3184aa0f51dd9cd170`). For preview, the generator takes the eight regional domain, metrics, resource group and usage operations from the regional projection and adds the dedicated append-mounts request from the [Team gateway extensions](team-gateway-extensions.json).

Of the 46 generated public controls, nine use the hosted Team-key Sandbox service and 37 use Sandbox/2026-08-20 POP. The [native contract](../src/agent_sandbox_sdk/_native_schema.py) maps 24 Snapshot, Volume, Team, API key and Quota operations. Automatic Key lookup uses independent read-only calls to the same production routes. The [native template projection](../src/agent_sandbox_sdk/_native_template_schema.py) supplies the five template operations and their wire types. Verify the template projection against the pinned native metadata with `python scripts/project_native_templates.py /path/to/sandbox-api.json --check`.

The [preview extensions](preview-control-extensions.json) add the native template-name prefix, Team and template plan fields, source image registry settings, image-copy destination and native response fields to the public types. The generator also uses the August request shape for ordinary and Layer builds. The action block and source image are optional. The service evaluates command and step arguments. [Alibaba Cloud Sandbox API metadata](https://api.aliyun.com/meta/v1/products/Sandbox/versions/2026-08-20/api-docs.json)

The Team-key Sandbox detail and list can return named mounts with their paths. The current Sandbox detail specification documents this field separately from the POP API. [Alibaba Cloud named volume mounts](https://help.aliyun.com/zh/agent-sandbox/append-mount-volume)

Base E2B 2.51.0 supplies the commands, files and PTY protocols used after binding a verified instance connection. [Data operations](../docs/data.md) · [Generator instructions](../scripts/README.md)

[Regional POP operations](regional-operations-2026-08-20.json) covers the eight domain, resource group, metrics and usage operations served by Sandbox/2026-08-20. To reconstruct this projection, run `python scripts/project_regional_operations.py CATALOG.json OUTPUT.json` with the official regional metadata. The deployed numerical domain pagination fields are recorded separately from the catalog fields in the projection script. [Regional catalog](https://api.aliyun.com/meta/v1/products/Sandbox/versions/2026-08-20/api-docs.json)

## Updating the POP reference

[`sandbox-api.json`](sandbox-api.json) is the byte-for-byte Sandbox/2026-08-20 public catalog fetched on 2026-12-28. Its SHA-256 is `d7c5b8cfbf8dbfb7f8d75b923932a6b7b04a67ab1d7f5010d0ee47540586535c`. The catalog includes all 46 published operations. The SDK's projections determine its supported operations. The 2026-12-15 target OpenAPI and the Team-key gateway use separate contracts. [Alibaba Cloud source](https://api.aliyun.com/meta/v1/products/Sandbox/versions/2026-08-20/api-docs.json)

For an update, download the official file, record its hash and compare it with the checked-in copy. Use formatted JSON for the review while retaining the original bytes in Git.

```bash
curl -fSsL https://api.aliyun.com/meta/v1/products/Sandbox/versions/2026-08-20/api-docs.json -o /tmp/sandbox-api.json
sha256sum /tmp/sandbox-api.json
diff -u <(python -m json.tool --sort-keys specs/sandbox-api.json) \
  <(python -m json.tool --sort-keys /tmp/sandbox-api.json)
```

Review operation and parameter changes, including nested schemas referenced by both requests and responses. For changes that affect the SDK, update the applicable projections and verify the actual request and result through the public methods. Commit the new reference at the same path so Git retains the previous source.

Compared with the catalog pinned by preview.1 (`b30f84a19f6a6152e933ece5d0fcfd7e3d546ebb764dbecf4f76f5224b1d33ed`), the operation set and endpoint values are identical. `CreateTemplate` and `UpdateTemplate` add `runtimeConfig.lifecycleHookConfig.preStop`, containing `exec.command` and `timeoutSeconds`. Template reads and write responses have no new hook field. `CreateSnapshot` and `DeleteSnapshot` gain documentation visibility declarations. The catalog also drops unused components and several examples.

Compared with the previous catalog (`05c4729f35ee69d95998fd57f76eefa947ca2cd353f11bcdb38c8f9841b7ef0f`), the changes are in RAM metadata. `GetMetricData` and `GetResourceUsage` gain RAM descriptions. The wildcard Team resource changes its `validationType` from `always` to `conditional`. Operations, their request and response schemas, and endpoints are identical.
