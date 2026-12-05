# Control and runtime contracts

The public Python resources use the operation parameters, nested structures and response field names in the [public control contract](control-2026-12-15.json). The supplied original has SHA-256 `975a5c6fc57a4cb2681defcb11b06ea3768c1d6189b1ac3184aa0f51dd9cd170`. It defines 57 operations. Six carry a disabled SDK exposure flag and five manage custom domains. The SDK exposes the remaining 46 through synchronous and asynchronous resource classes. Standalone domain, resource group, tag, metric and resource usage APIs remain available through native POP.

The preview translates requests into the hosted Team-key Sandbox service and 33 native POP operations from Sandbox/2026-08-20. The private [native contract](../src/agent_sandbox_sdk/_native_schema.py) retains the 33 Native operations, 29 Native schemas and direction-specific validation overrides from the reviewed compiler output at commit `a6b9328`. Only the Native subset of that artifact is used for the signed transport. Input and output mappings are operation-specific. Results keep the observed HTTP status and may omit values the service did not supply.

Base E2B 2.51.0 supplies the commands, files and PTY protocols used after binding a verified instance connection. [Data operations](../docs/data.md) · [Generator instructions](../scripts/README.md)
