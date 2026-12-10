# Verify preview Team credential writes and publish their actual return values

Status: implemented

## Problem

Four method entries had signatures and no service output. The guide also allowed readers to infer that an active Key could be deleted directly. A successful token lookup could not establish whether the credential could be used, rotated and revoked.

## Decision

Capture each result immediately on return from the installed preview SDK. Use fresh, exclusively owned Teams. Verify readback of the new name, old and new credential use at the Sandbox endpoint, deactivation, and absence after deletion. Keep the four handbook examples aligned with the same synchronous run. Supply one complete runnable program.

## API Design

Public methods and wire parameters retain their existing contracts. Users explicitly switch an owned Key to `inactive` before deletion. The example treats an empty optional Key environment variable as omitted. The test-only official POP client handles native template cleanup in its own disposable Team.

## Alternatives considered

Projecting a sample response from the schema would not establish success on the current service. Silently deactivating a Key inside the product's delete method would add a second mutation to the caller's request.

## Dependencies

The preview wheel and pinned E2B library, regional POP and Express endpoints, RAM privileges on the owned fixtures and the native fixture-management SDK. Application users install the normal preview dependencies.

## Test Strategy

Exercise both client modes on the service, save call-site output with secrets excluded, compare all 93 guide entries with their sources and inspect the ownership checks independently. Run the public examples and installed-wheel regression suites separately.

## Acceptance criteria

The four positive examples have independently checked effects. Rejections, limitations and any intermediate cleanup failure are traceable. The final resource checks cover the actual Teams, Keys, instances and templates created by the probes. See the [verification record](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/299b313e050566987d5028d4df3d6b16475ebc17/.agents/evidence/verify/2026-12-04-preview-key-lifecycle.md).
