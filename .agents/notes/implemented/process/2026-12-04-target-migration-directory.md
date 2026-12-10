# Pin the target implementation used by the migration guide

Status: implemented

## Problem

The December POP implementation and the earlier release branch share the package version `0.0.1`. Following the previous installation command while PR #19 was open retrieved the earlier implementation with a different method set.

## Decision

Identify the compared preview and target revisions. Install the target by immutable Git commit and check the public Team creation signature. Show the entry point for each of the five cloud capabilities readers asked about.

## API design

The December contract exposes five custom-domain methods. Its six opt-outs cover metrics, usage, resource-group moves and standalone resource tags. Retained resource fields follow their own operations' contracts.

## Alternatives considered

A package-version check alone succeeds for both implementations. Checking the public `name` parameter also distinguishes the intended client.

## Dependencies

The migration reference uses the preview package API at `6afa95a`, the December control code at `acecb7d` and the supplied POP version `2026-12-15`.

## Test strategy

Install each revision independently, inspect public sync and async bindings, match the 51 migration rows against the December wheel, verify the original contract, and run the guide's complete source installation in a new environment.

## Acceptance criteria

The documented install obtains the specified commit. The five capabilities' entries and the retained resource fields can be verified from those packages. [Verification](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/0a8b6f5a6ec1e12759470820954b98c272433205/.agents/evidence/verify/2026-12-04-target-migration-directory.md)

The December 5 guide revision uses preview `a6b9328` for the comparison. It covers the newly accessible connection template ID, current Sandbox sizing fields, their corresponding target paths and the raw keys available in older preview installations. [Field review](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/0a8b6f5a6ec1e12759470820954b98c272433205/.agents/evidence/verify/2026-12-05-control-field-names.md)
