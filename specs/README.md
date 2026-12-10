# Control and runtime contracts

The [versioned control contract](control-2026-12-15.json) contains the 48 operations retained in this release's projection. The supplied original has SHA-256 `975a5c6fc57a4cb2681defcb11b06ea3768c1d6189b1ac3184aa0f51dd9cd170`. Six operations have SDK exposure disabled and five custom domain operations use native POP. The synchronous and asynchronous clients each expose 38 control operations across Sandbox, Template, Team, ApiKey, Quota, Volume and Snapshot.

Nine operations use the hosted Team-key Sandbox service, including the dedicated append-mounts request. The other 29 use Sandbox/2026-08-20 POP. The [native contract](../src/agent_sandbox_sdk/_native_schema.py) contains the mappings for 24 operations. The [native template projection](../src/agent_sandbox_sdk/_native_template_schema.py) supplies the five template operations and their wire types. Verify the template projection against the pinned native metadata with `python scripts/project_native_templates.py /path/to/sandbox-api.json --check`.

The [preview extensions](preview-control-extensions.json) add the native template-name prefix, Team and template plan fields, source image registry settings, image-copy destination and native response fields to the public types. The generator applies them to this checkout only. The source metadata has SHA-256 `b30f84a19f6a6152e933ece5d0fcfd7e3d546ebb764dbecf4f76f5224b1d33ed`. [Alibaba Cloud Sandbox API metadata](https://api.aliyun.com/meta/v1/products/Sandbox/versions/2026-08-20/api-docs.json)

The Team-key Sandbox detail and list can return named mounts with their paths. The current Sandbox detail specification documents this field separately from the POP API. [Alibaba Cloud named volume mounts](https://help.aliyun.com/zh/agent-sandbox/append-mount-volume)

Base E2B 2.51.0 supplies the commands, files and PTY protocols used after binding a verified instance connection. [Data operations](../docs/data.md) · [Generator instructions](../scripts/README.md)
