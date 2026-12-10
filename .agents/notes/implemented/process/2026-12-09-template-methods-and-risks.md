# Multi-size template method index and failure cases

## Problem

The seven method diagrams had lost their lookup table. The guide also described an omitted size as a successful creation and did not describe a failed attempt to restore an earlier update.

## Decision

Restore the two-column index in the [existing design](../../../design/多规格模板与批量操作设计.md). Describe the five failure cases immediately after permissions, call counts and retries.

## API design

The index covers five Template methods and two Sandbox methods. CPU and memory together select multi-size creation. A partial size or no size takes the ordinary one-request path.

## Alternatives considered

A second design or a new public resolver would add another place to maintain the same rules. The current client already reports progress per size.

## Dependencies

Regional template actions determine which writes are accepted, which configurations build and what RAM can authorize.

## Test strategy

Check POP metadata, compare the documentation with both clients, capture their actual request fields on local transports, and exercise a failed update followed by a failed restore.

## Acceptance criteria

Each table row links to its diagram. The design covers leftover templates, build failure after acceptance, partial writes, permissions and how to check each original ID. [Verification](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/299b313e050566987d5028d4df3d6b16475ebc17/.agents/evidence/verify/2026-12-09-template-methods-and-risks.md)
