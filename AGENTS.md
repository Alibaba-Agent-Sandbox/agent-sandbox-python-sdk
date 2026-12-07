# Agent Sandbox Python SDK

Read [CONTRIBUTING.md](CONTRIBUTING.md), the [implementation decision](.agents/notes/implemented/feature/2026-12-02-python-sdk.md) and the [definition of done](.agents/definition-of-done.md). Check this repository's branch and diff before editing.

- `main` builds the current-API preview. `0.0.1` builds the target Template/Sandbox release. Keep POP business parameter names consistent. Verify branch-specific credentials and return types against the current service and the supplied target contract. Scope the backend and verification claims to the branch.
- Public cloud methods follow E2B's resource style with POP parameter names in snake_case. Retain path/query/body locations, nested fields, permission scope, response semantics, omitted values and explicit null. Unsupported operations must fail before a remote write.
- The two sandbox types are `client.Sandbox` and `client.AsyncSandbox`. Reuse the base E2B commands, filesystem and PTY objects and signatures. Bind a verified runtime route and version. Keep cloud credentials, envd tokens and business traffic tokens separate.
- Direct custom domain, resource group and tag management, metrics and resource usage to native POP APIs. Preserve resource-owned fields and generic file content conversion. A plain string passed to E2B file writing is content.
- The [source](src/AGENTS.md), [tests](tests/AGENTS.md), [design](design/AGENTS.md) and [specs](specs/AGENTS.md) have specific instructions. The [engineering index](.agents/README.md) distinguishes current work from historical research.
- Write version comparisons as a two-column table of Python methods and differences a caller can observe in arguments, results, permissions or behavior. Keep transport mappings, design rationale and verification records in `.agents/`.
- User-facing installation, configuration, examples and limitations belong in `docs/`. Internal evidence belongs in `.agents/`. Preserve supplied contracts and existing user edits. No runtime dependency may use a sibling project, CLI, design file or historical research snapshot.
