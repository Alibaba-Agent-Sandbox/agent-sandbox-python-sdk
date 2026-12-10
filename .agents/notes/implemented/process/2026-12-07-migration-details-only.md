# Method-by-method upgrade guide

Status: implemented

## Problem

The upgrade guide repeated method names in two category lists before showing the changes for each method.

## Decision

Keep the method and change table as the guide's sole table. The contributor instructions now describe that format.

## API design

Each detailed row keeps its Python method name, input and output changes, anchor, and applicable compatibility marker.

## Alternatives considered

An abbreviated category index would still repeat the detailed table.

## Dependencies

The release and December candidate branches maintain the same migration guide.

## Test strategy

Compare the detailed section with its base revision and check the table structure and document links.

## Acceptance criteria

Both copies match, have one table, and preserve every detailed row. [Verification](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/0a8b6f5a6ec1e12759470820954b98c272433205/.agents/evidence/verify/2026-12-07-migration-details-only.md)
