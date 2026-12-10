# Python return examples in the preview method guide

Status: implemented

## Problem

The reference described the outcome of tests. A reader looking up Sandbox.list still had to infer which call returned the pager, what a row contained, and which attributes held the state.

## Decision

Pair a method call with the Python values the caller can retrieve. Show nested resource models, page items, command handles, callbacks and local file values using public attributes. Use the executed input and the observed value together. Identify omissions and redacted identifiers.

## API Design

The guide describes the existing preview wheel. For restricted operations it gives the observed exception and the point at which the SDK raises it. For a method with no successful cloud response it identifies the declared model and the missing observation.

## Alternatives considered

Dumping the full model can expose credentials or account data. Several result models suppress their dataclass representation. Selecting fields demonstrates ordinary usage and allows sensitive strings to be removed before a capture is saved.

## Dependencies

The fixed preview wheel, E2B 2.51.0, the current Hangzhou service and earlier per-method real service records provide the examples. Local recipe and file operations can be exercised offline.

## Test Strategy

Collect direct projections through an installed wheel. Where an earlier cloud probe preserved specific field values in its assertions, compare the source of the assertion and the passing observation. Review public signatures, pagination, asynchronous callbacks and the recorded version. Keep the failed path available for comparison.

## Acceptance criteria

Each preview entry has either an observed success example, a verified local refusal, or an explicit statement that its successful return has yet to be observed. Cloud and local examples can be traced to their inputs and evidence. See the [verification record](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/299b313e050566987d5028d4df3d6b16475ebc17/.agents/evidence/verify/2026-12-03-preview-return-examples.md).
