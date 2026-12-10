# Review of template arguments and multi-size operations

Status: implemented

## Problem

The preview reference gave different descriptions of the same CPU field. The proposal also promised recovery with a creation token while showing only a lookup by operation ID.

## Decision

Document accepted arguments, actual return values and required permissions at each preview method. In the proposal, show which ID a caller passes and receives, when a template can start an instance, and how to inspect a partial operation.

## API design

The SDK code is unchanged. The [proposal](../../../design/多规格模板与批量操作设计.md) specifies one read-only lookup by operation ID or original creation token. It depends on cloud records that can identify the original members and the outcome of each write.

## Alternatives considered

A retry by name could select a different template after deletion and re-creation.

## Dependencies

The preview adapter and August metadata describe the current service. The supplied December OpenAPI describes single-template calls. Neither provides a multi-size operation lookup.

## Test strategy

Compare the preview input and output tables with the installed package and saved service examples. Challenge the design with conflicting size choices, partial deletion and a lost creation response.

## Acceptance criteria

One field has the same meaning throughout the reference. The proposal covers the 18 affected methods and identifies every new entry point as proposed. See [verification](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/299b313e050566987d5028d4df3d6b16475ebc17/.agents/evidence/verify/2026-12-08-template-clarity-review.md).
