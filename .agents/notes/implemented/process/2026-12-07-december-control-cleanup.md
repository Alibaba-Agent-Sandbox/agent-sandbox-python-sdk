# Remove legacy branches from the December control client

Status: implemented

## Problem

The December generator requires a JSON schema for each success. The runtime still handled legacy embedded status and empty responses. The model compiler and typing generator also emitted state they never used.

## Decision

Decode the declared success status and schema directly. Remove the duplicate name table, obsolete typing mode, unused version flag and private connection argument. Keep the checks for non-success, undeclared status, malformed data and identity mismatch.

## API design

All 46 control operations keep their sync and async signatures and response types. The public EmptyOperationResult import remains available.

## Alternatives considered

The current-service response adapter and the earlier target contract actually use some legacy success shapes. This deletion is scoped to the December contract.

## Dependencies

The supplied December OpenAPI and the locked SDK dependencies determine the accepted shapes and the data-method implementation.

## Test strategy

Compare all operation fixtures, including undeclared successes and cloud errors. Verify the signed repeated-state query and the installed-wheel envd path.

## Acceptance criteria

The canonical projection and public stubs reproduce. The guide shows each method’s observable migration differences and explains raw success codes once. [Verification](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/0a8b6f5a6ec1e12759470820954b98c272433205/.agents/evidence/verify/2026-12-07-december-control-cleanup.md).
