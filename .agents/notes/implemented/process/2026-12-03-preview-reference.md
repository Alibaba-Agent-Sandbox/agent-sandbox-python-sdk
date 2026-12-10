# Preview reference and cloud verification

Status: implemented

## Problem

Readers could find a method and its parameters but could miss a preview wire default, its returned field structure, or a difference in the resources exported by the two branches. Several data-reference tables also required users to interpret test-run verdicts.

## Decision

Keep each method's signature, example, observed result and relevant service limitations together. Record per-artifact outcomes and execution locations in engineering evidence. Compare the exports of the two actual branches in the migration guide.

## API Design

The preview uses the existing bound resource methods. Its compatibility service sends a default timeout when connecting a sandbox and its list and detail operations return preview-specific models. The generated model types define nested volume-mount fields. The target branch still exports domain, metrics and usage operations that the current preview sends users to the native POP APIs to access.

## Alternatives considered

A single coverage percentage would combine local transformations, pagination, credential-sensitive writes, successful backend operations and unavailable service features. Each has a different observable result.

## Dependencies

The release branches, installed preview wheel, fixed E2B 2.51.0, Hangzhou control service and archived per-method evidence provide the comparison.

## Test Strategy

Compare the method reference against the installed package. Exercise the documented read-only inventory and check selected identities and state filters in both calling modes. Preserve earlier observations against their original artifact.

## Acceptance criteria

The reference describes the observed behavior, gives the differing branch exports and allows users to distinguish missing values and unsupported operations. The [verification record](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/299b313e050566987d5028d4df3d6b16475ebc17/.agents/evidence/verify/2026-12-03-preview-reference.md) identifies the exact artifact, cloud observations and remaining production coverage.
