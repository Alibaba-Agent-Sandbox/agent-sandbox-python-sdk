# Control contract sources

The `0.0.1` branch uses the supplied SbxGW POP API v2 contract with API version `2026-12-15`. The source file `openapi (3).json` has SHA-256 `975a5c6fc57a4cb2681defcb11b06ea3768c1d6189b1ac3184aa0f51dd9cd170`. The version in the route and signed POP header is independent of the Python distribution version.

The supplied contract contains 57 operations and 110 component schemas. The distributed protocol projection retains 48 operations and 98 component schemas, including wire names, references, parameter locations, content types, constraints, response statuses, security declarations and SDK exposure flags. Six operations for resource groups, tags, metrics and resource usage carry `x-sandbox-sdk-expose: false`. The SDK uses 37 December control operations. Five domain operations and the regional resource group, metric and usage methods use the August regional contract in the same synchronous and asynchronous clients. [Public protocol projection](control-2026-12-15.json)

To regenerate or check the runtime files and type declarations from a clean checkout, run these commands.

```sh
python scripts/generate_control_sdk.py
python scripts/generate_control_sdk.py --check
```

A maintainer with the original file can reproduce and compare the projection independently with the following command.

```sh
python scripts/project_control_contract.py --check '/path/to/openapi (3).json'
```

The compiled runtime preserves OpenAPI `nullable`, omittable fields, composition and required properties. The source prose additionally permits explicit JSON null for `CreateApiKeyInput.allowedVpcs` and `UpdateApiKeyInput.ipWhitelist`, `ipBlacklist` and `allowedVpcs`. Those four input exceptions are named in the compiler. The corresponding output fields retain their own schema. A future Sandbox state can be read from a result as a string. Input state filters accept the contract's declared values.

For a service upgrade, preserve this input and its identity. Compare a new source and regenerate against the new version before changing the SDK contract. The optional [E2B Python plugin](https://github.com/Alibaba-Agent-Sandbox/data-plane-plugin/tree/main/e2b/python/1.0.0) pins [E2B 2.51.0](https://pypi.org/project/e2b/2.51.0/). The control SDK works without it.

[Response extensions](response-extensions.json) describe typed fields a service can supply in a receipt or page, independently of the request contract. Missing values stay absent.

[Regional POP operations](regional-operations-2026-08-20.json) supplies the eight operations served by Sandbox/2026-08-20. To reconstruct this projection, run `python scripts/project_regional_operations.py CATALOG.json OUTPUT.json` with the official regional metadata. The deployed numerical domain pagination fields are recorded separately from the catalog fields in the projection script. [Regional catalog](https://api.aliyun.com/meta/v1/products/Sandbox/versions/2026-08-20/api-docs.json)
