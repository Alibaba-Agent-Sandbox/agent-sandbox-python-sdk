# Manage second-generation templates and their sandbox instances in preview

## Problem

The preview generator deliberately skipped the current service's five template operations and the transport rejected the public methods before sending a request. The tests enshrined those rejections. The native template API was already callable. A similar exclusion hid the Team-key service's TCP endpoint allocation. [Issue 40](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/issues/40)

## Decision

Use the existing signed POP client for template CRUD. Use the actual current Sandbox service for its lifecycle and endpoint allocation. Public request keywords and nested structures continue to be generated from the supplied December OpenAPI. Return observed business fields and expose HTTP metadata independently.

## API design

Create ordinary templates as generation two. List ordinary templates only when the service identifies the generation, and recognize Layer templates by their explicit type. Refill mixed native pages without skipping a visible match. Get, update and delete verify the Team and physical template identity. Update and delete require read permission for the preflight. Write receipts preserve the returned physical ID. Reads and tag filters distinguish the native input and output tag field names. The current update endpoint cannot reset overrides via null or update a Layer. The declared target QoS values have no verified mapping to the older plans.

Named sandbox creation resolves exactly one second-generation ordinary template through RAM on the requested Team. Physical template ID creation still works with an explicit Team key. Snapshot-name restore accepts the qualified name. The current gateway may interpret a UUID as a snapshot and fall back to a same-named template, so preview rejects ambiguous sources. The existing gateway can also represent full-memory timeout actions, automatic resume, supported network rules, custom IDs, named volumes and part of the managed identity config. Calls that cannot express the target operation retain their field-specific restriction. L4 allocation requires the platform entitlement and a running instance with ingress VPC. An empty pause or delete receipt compares equal to an empty dictionary and serializes to `{}`. Populated receipts expose their real fields.

## Alternatives considered

Old E2B template aliases do not establish physical template identity and Team ownership. A follow-up read after a successful write could hide the created resource when the caller lacks read permission. Deriving a new connection from a failed receipt would lose the identity reported by the service. The SDK takes one write action and leaves follow-up reads under caller control.

## Dependencies

The private template schema was extracted from the fixed native metadata, SHA-256 `1ec31f2cbf1e8c1feab4205208cfa04cf2ac9f235de4dd8956809e2ba9de0c5a`. The public contract still comes from `openapi (3).json`. The SDK runs without either source file. The base E2B dependency remains 2.51.0.

## Test strategy

Compile both contract projections, exercise success and error responses in the installed SDK, then call the real Hangzhou service with disposable resources through both sync and async interfaces. Cross-check write effects with separately issued reads, real file bytes and terminal or missing records. [Verification](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/299b313e050566987d5028d4df3d6b16475ebc17/.agents/evidence/verify/2026-12-07-gen2-preview-templates.md)

## Acceptance criteria

Users can manage an ordinary second-generation template, create and reconnect a sandbox, read back stored content, create a snapshot and restore it into a distinct instance. Cloud access restrictions and unverified options are labeled for the environment tested. Separate network evidence covers service entitlement, ownership and cleanup. The updated migration guide is maintained on the release/target line.
