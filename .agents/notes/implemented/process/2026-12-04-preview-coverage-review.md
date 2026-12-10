# Review preview coverage against the current native catalog

Status: implemented

## Problem

The migration guide pointed to generic resource management for a Team move. Alibaba Cloud now lists a Sandbox-specific operation for that task.

## Decision

Document the native operation and its exact JSON fields in the migration guide. Resource-group management stays with the native POP service.

## API design

The documented Team move uses `ChangeResourceGroup`. The request takes `resourceType`, `resourceId` and `newResourceGroupId` as required strings.

## Alternatives considered

A separate resource-group client would expand the preview's agreed scope.

## Dependencies

The current Alibaba Cloud Sandbox catalog supplies the native contract. The supplied draft remains the source for the Team-scoped target Template and Sandbox operations.

## Test strategy

Compare the installed methods, source contracts and examples. Check the published metadata and keep a distinction between local tests, prior cloud mutations and this review's live reads.

## Acceptance criteria

Users can find the native Team move and its required fields. The [review results](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/299b313e050566987d5028d4df3d6b16475ebc17/.agents/evidence/verify/2026-12-04-preview-coverage-review.md) distinguish method coverage from outstanding production conditions.
