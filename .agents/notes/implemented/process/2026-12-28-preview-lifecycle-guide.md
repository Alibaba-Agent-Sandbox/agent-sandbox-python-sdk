# Preview lifecycle guide and POP catalog refresh

Status: implemented

## Problem

The template guide listed the destruction hook parameters without showing how to use them. A later revision of the August catalog needed review for other lifecycle changes.

## Decision

Show template hook submission, how to verify its effect, and how to configure instance pause and automatic resume. Document the client's next action after a creation timeout or cancellation with an unknown outcome. Replace the POP catalog reference with the exact downloaded bytes and record the RAM metadata changes.

## API design

The August catalog revisions have identical public operations, endpoint values, requests and responses. The template hook remains an input to template creation and update. Sandbox expiration and pause remain instance settings on the Team gateway. The SDK runtime requires no changes.

## Alternatives considered

Standalone event and retention schemas have no corresponding public catalog operations. Adding methods for them would expose a contract that callers cannot use.

## Dependencies

[August POP catalog](https://api.aliyun.com/meta/v1/products/Sandbox/versions/2026-08-20/api-docs.json), [Express pause and resume](https://help.aliyun.com/zh/agent-sandbox/pause-and-resume), and the [preview compatibility decision](../feature/2026-12-28-preview-api-compatibility.md).

## Test strategy

Compare the original catalog bytes and decoded request and response schemas, verify all checked-in projections, check documentation links and rerun the local SDK transport tests.

## Acceptance criteria

The guide shows supported SDK arguments, meaningful receipt fields and how to verify hook execution. The review identifies the catalog changes and the regeneration produces identical runtime schemas. Hook execution, PrivateLink reachability and idempotency replay in a deployed region require cloud verification.
