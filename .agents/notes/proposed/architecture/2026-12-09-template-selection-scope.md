# Template selection in the unpublished SDK

Status: proposed

## Problem

The design listed SDK helpers alongside cloud operations. It also implied that a caller with only a Team key could identify the default size from any template ID.

## Decision

Keep size selection inside the operations that need it. Use one [shared Python and Go proposal](../../../design/多规格模板与批量操作设计.md). The user confirmed that both SDKs are unpublished and need no compatibility path for earlier SDK interfaces.

## API Design

Five Template methods and two Sandbox methods participate. Template details expose the size IDs. A direct launch with an explicit Team key, a known ID and no size can use that ID when the caller lacks template read access. The creation receipt alone may contain a name or omit the template identifier. Operations on an existing instance retain their own authorization and return contracts.

## Alternatives considered

A separate public resolver would add a call for information already available in template details. Requiring template read permission for every instance operation would also prevent legitimate instance-only calls.

## Dependencies

The preview uses the regional template APIs and the target Team's Sandbox API key. This is a revision of the plan for both languages.

## Test Strategy

Compare the operation catalogs, both preview implementations and saved regional receipts. [Verification](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/299b313e050566987d5028d4df3d6b16475ebc17/.agents/evidence/verify/2026-12-09-template-selection-scope.md)

## Acceptance criteria

The seven affected methods have explicit inputs, outcomes and flowcharts. The plan distinguishes the service-supplied identifier from a verified default ID. Future implementation and cloud acceptance are separate tasks.
