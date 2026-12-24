# SDK source

`agent_sandbox_sdk` contains the public client, resource methods, typed models, local template and file helpers, cloud transport and the plugin interface. The optional [E2B plugin](https://github.com/Alibaba-Agent-Sandbox/data-plane-plugin/tree/main/e2b/python/1.0.0) owns envd discovery and data operations. Control schemas are compiled into the wheel. The public API has no dependency on repository scripts or a CLI.

See the [implementation decision](../.agents/notes/implemented/feature/2026-12-24-data-plane-ownership.md) and [test map](../tests/README.md).
