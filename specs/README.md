# Control contract sources

The `0.0.1` branch uses the supplied SbxGW POP API v2 contract with API version `2026-12-15`. The source file `openapi (3).json` has SHA-256 `975a5c6fc57a4cb2681defcb11b06ea3768c1d6189b1ac3184aa0f51dd9cd170`. The version in the route and signed POP header is independent of the Python distribution version.

[Public protocol projection](control-2026-12-15.json) contains all 57 operation IDs and all 110 component schemas. It retains wire names, references, parameter locations, content types, development-relevant constraints, response statuses, security declarations and SDK exposure flags. It excludes internal deployment annotations, prose and examples. Six operations have `x-sandbox-sdk-expose: false`. The generator emits 51 public control methods in each of the synchronous and asynchronous resource families.

To regenerate or check the runtime files and type declarations from a clean checkout, run these commands.

```sh
python scripts/generate_control_sdk.py
python scripts/generate_control_sdk.py --check
```

A maintainer with the original file can reproduce and compare the projection independently with the following command.

```sh
python scripts/project_control_contract.py --check '/path/to/openapi (3).json'
```

The compiled runtime preserves OpenAPI `nullable`, omittable fields, composition and required properties. The source prose additionally permits explicit JSON null for `CreateApiKeyInput.allowedVpcs` and `UpdateApiKeyInput.ipWhitelist`, `ipBlacklist` and `allowedVpcs`. Those four input exceptions are named in the compiler. The corresponding output fields retain their own schema. Resource success responses reject write-only values such as certificate private keys. A future Sandbox state can be read from a result as a string. Input state filters accept the contract's declared values.

For a service upgrade, preserve this input and its identity. Compare a new source and regenerate against the new version before changing the SDK contract. The base data-plane implementation remains pinned to E2B Python 2.51.0. [E2B package](https://pypi.org/project/e2b/2.51.0/)
