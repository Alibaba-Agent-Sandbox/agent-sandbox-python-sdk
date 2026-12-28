# Agent Sandbox Python SDK

Read [CONTRIBUTING.md](CONTRIBUTING.md), the [implementation decision](.agents/notes/implemented/feature/2026-12-02-python-sdk.md) and the [definition of done](.agents/definition-of-done.md). Check this repository's branch and diff before editing.

- `main` builds the current-API preview. `0.0.1` builds the target Template/Sandbox release. Generate supported preview control signatures and result members from the versioned control contract, applying the preview resource exclusions. Keep legacy spellings and request composition private to the adapters. Verify branch-specific credentials and return types against the current service and the supplied target contract. Scope the backend and verification claims to the branch.
- Public cloud methods follow E2B's resource style with POP parameter names in snake_case. Retain path/query/body locations, nested fields, permission scope, response semantics, omitted values and explicit null. Unsupported operations must fail before a remote write.
- Preview exposes Sandbox, Template, Snapshot, Volume, CustomDomain, ResourceUsage, Team, ApiKey, Quota, ResourceGroup and Metrics. CustomDomain, ResourceUsage, ResourceGroup and Metrics use the production Sandbox/2026-08-20 contract. Keep automatic Team Key lookup read-only and independent of public administration methods. Exclude TemplateCache, WarmPool and standalone ResourceTag from SDK implementation and generated contracts.
- The two sandbox types are `client.Sandbox` and `client.AsyncSandbox`. Reuse the base E2B commands, filesystem and PTY objects and signatures. Bind a verified runtime route and version. Keep cloud credentials, envd tokens and business traffic tokens separate.
- Use explicit local file conversions for input content. A plain string passed to E2B file writing is content.
- The [source](src/AGENTS.md), [tests](tests/AGENTS.md), [design](.agents/design/AGENTS.md) and [specs](specs/AGENTS.md) have specific instructions. Use the [engineering index](.agents/README.md) to find proposals and decisions.
- Write the preview READMEs, package descriptions, user guides, examples and diagnostics for users of the Alibaba Cloud hosted Express service. Cover the SDK they are using. Keep cross-release comparisons in the destination release.
- User-facing installation, configuration, examples and limitations belong in `docs/`. Keep reusable tests in `tests/` and decisions in `.agents/notes/`. Store run logs outside the repository or as CI artifacts. Method guides pair SDK calls with genuine, redacted results. Preserve supplied contracts and existing user edits. No runtime dependency may use a sibling project, CLI, design file or historical research snapshot.

## Keep business rules in the API

Forward every expressible input to its documented endpoint. Preserve omissions, empty values, casing, zero and false. Return service values, errors and request IDs. Do not turn a regional observation into an allowlist, range check, default filter, extra lookup, metadata marker or response filter.

A local rejection requires a concrete reason such as an unencodable request, conflicting credential or resource identities, or an explicit SDK operation such as selecting a template size. Explain which field would be lost or misrouted. Keep these exceptions narrow. Add an HTTP regression that checks the actual request and service error, or verifies zero requests when no faithful representation exists.
