# Agent Sandbox Python SDK

Read [CONTRIBUTING.md](CONTRIBUTING.md), the [implementation decision](.agents/notes/implemented/feature/2026-12-02-python-sdk.md) and the [definition of done](.agents/definition-of-done.md). Check this repository's branch and diff before editing.

- `main` builds the current-API preview. `0.0.1` builds the target Template/Sandbox release. Generate all preview control signatures and result members from the same public projection as 0.0.1. Keep legacy spellings and request composition private to the adapters. Verify branch-specific credentials and return types against the current service and the supplied target contract. Scope the backend and verification claims to the branch.
- Public cloud methods follow E2B's resource style with POP parameter names in snake_case. Retain path/query/body locations, nested fields, permission scope, response semantics, omitted values and explicit null. Unsupported operations must fail before a remote write.
- In the preview, direct custom domain, resource group management, resource tag management, metrics and resource usage tasks to their POP APIs. Preserve these fields when they belong to another supported resource's contract. See the [compiled scope](specs/README.md).
- The two sandbox types are `client.Sandbox` and `client.AsyncSandbox`. Reuse the base E2B commands, filesystem and PTY objects and signatures. Bind a verified runtime route and version. Keep cloud credentials, envd tokens and business traffic tokens separate.
- Use explicit local file conversions for input content. A plain string passed to E2B file writing is content.
- The [source](src/AGENTS.md), [tests](tests/AGENTS.md), [design](.agents/design/AGENTS.md) and [specs](specs/AGENTS.md) have specific instructions. Use the [engineering index](.agents/README.md) to find proposals, decisions and verification records.
- Write the preview READMEs, package descriptions, user guides, examples and diagnostics for users of the Alibaba Cloud hosted Express service. Cover the SDK they are using. Keep cross-release comparisons in the destination release.
- User-facing installation, configuration, examples and limitations belong in `docs/`. Internal evidence belongs in `.agents/`. Preserve supplied contracts and existing user edits. No runtime dependency may use a sibling project, CLI, design file or historical research snapshot.
