# Explain second-generation control operations in the migration guide

Status: implemented

## Problem

The migration table treated absent template adapters as a cloud limitation, conflated the source of an instance with the compatibility of snapshots, and described raw successful HTTP status values as routine SDK breaking changes.

## Decision

Compare the updated preview and the December SDK candidate on second-generation resources. Document differences a caller can act on and keep the same guide in the release and candidate branches.

## API design

Show the actual business acknowledgement for a pause and how to obtain HTTP metadata separately. For instance details handle a successful terminal record and a 404, and propagate other errors. Keep the distinct meanings of “terminated” and “not visible” in the explanation.

## Alternatives considered

Listing every shared call and wire code would obscure parameter, authorization and return differences. Assuming that a 404 proved deletion would report an incorrect cause for inaccessible resources.

## Dependencies

The guide describes the updated SDK adapters and the supplied December contract. Positive target cloud results require a deployment offering that API.

## Test strategy

Check the two guide copies byte for byte, run the documented result handling on installed packages with a controlled HTTP service, and run the repository's link and documentation checks.

## Acceptance criteria

Each remaining row identifies a user-visible difference. The pause and lookup samples work as written, and snapshot eligibility is scoped to the requested operation. [Verification](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/0a8b6f5a6ec1e12759470820954b98c272433205/.agents/evidence/verify/2026-12-07-generation-two-migration.md)
