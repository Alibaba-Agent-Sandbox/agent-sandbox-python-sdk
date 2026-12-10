# One public Python control contract on the current service

Status: implemented in this source branch

## Problem

The previous preview accepted service-specific field names and returned different object and page structures. For example, a caller used `Team.create(team_name=...)` and `Team.list(page_size=...)`. Applications need to use the field names and object shapes defined by the supplied `openapi (3).json`. [Issue 27](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/issues/27)

## Decision

Generate the public control resources from the same checked-in API projection used for the December contract. The current managed service remains the transport. The two private adapters implement the mappings for existing POP and Team-key operations. Superseded names have no public keyword aliases.

## API design

Wire names become Python snake_case at every defined object level. The public identifiers include `team_id`, `template_id` and `sandbox_id`. A declared `name` remains `name`. User-provided map keys keep their original spelling. Both call modes accept the same method-specific arguments, including omission, explicit null where allowed, empty containers, and operation-specific query and body structures. Local E2B-style helpers and the base E2B data objects retain their own signatures. Applications can read `result.team.name`, `item.source_sandbox_id` and `sb.result.sandbox.sandbox_id` through the same nested model types. Where the current service omits fields, these contain `UNSET`. An empty success receipt carries its real HTTP status. Unsupported inputs raise before a mutation. Six remote operations have no supported current-service implementation.

## Alternatives considered

Exposing a second public spelling would allow two forms of the same business input and complicate conflict handling. Copying input into an empty service receipt can misrepresent the state after a concurrent change. A follow-up read has different permissions, timing and failure modes. The adapter instead returns the observed result and lets callers request further detail explicitly.

## Dependencies

The public source is the supplied OpenAPI with SHA-256 `975a5c6fc57a4cb2681defcb11b06ea3768c1d6189b1ac3184aa0f51dd9cd170`. The private native schema originates from the reviewed Sandbox/2026-08-20 metadata already compiled in `a6b9328`. Current Sandbox controls use a Team-scoped key. Runtime operations use the returned envd credentials and the base `e2b==2.51.0` dependency.

## Test strategy

Independently compare installed sync and async calls to the original API, including path, query and JSON placement, defaults, nested inputs and returned objects. Exercise the current wire adapters, signed transport, scoped key operations, pagination, sparse receipts and unsupported cases. For accepted cloud operations, check the real returned models, inspect writes independently, and remove owned resources. [Verification](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/299b313e050566987d5028d4df3d6b16475ebc17/.agents/evidence/verify/2026-12-05-preview-canonical-control.md)

## Acceptance criteria

A user can call the supported current-service operations using the December public parameter structure and read the corresponding model fields. Incompatible semantics and missing values are explicit. User documentation and executable examples use the public names and show actual outputs. Historical evidence retains the package identity that produced it.
