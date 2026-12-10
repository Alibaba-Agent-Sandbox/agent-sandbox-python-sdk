# Verify the installed preview wheel against the hosted Hangzhou service

## Problem

The package version is shared by several source revisions. Previous service results and the local suite did not establish method-level coverage for the wheel built from `f100dec`.

## Decision

Pin one wheel and run every documented method on its applicable public object. Capture the Python input, returned value or stated projection and the observed effect. Compare the same real Sandbox from the workstation and the region. Keep each original failure when repeating an operation.

## API design

The verified surface comprises 46 control operations, 25 instance data methods and 21 helper methods. Five instance-bound lifecycle forms reuse their corresponding control method. The six preview limitations are exercised on both public receivers.

## Alternatives considered

Checking only the HTTP acknowledgement could miss lost writes or unfinished deletion. A successful regional session also leaves the workstation transport behavior unresolved. The record includes independent reads and both client locations.

## Dependencies

The installed product uses the existing locked dependencies. The native POP client only prepares and reconciles private test fixtures. Regional workers use the same wheel and drift-check its imported files.

## Test strategy

Run sync and async control lifecycles, compare base and second-generation envd methods, and exercise local helpers with the real filesystem and remote byte round trips. Independently review the calls, ownership, output projections, method counts and failure phases.

## Acceptance criteria

Every method has a result for each applicable mode. Provisioned resources are reconciled and cleaned up. Service limitations and failed workstation cases retain their measured outcomes. [Verification and method-level samples](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/299b313e050566987d5028d4df3d6b16475ebc17/.agents/evidence/verify/2026-12-07-preview-method-acceptance.md).
