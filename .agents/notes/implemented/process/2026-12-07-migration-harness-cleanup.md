# Clarify migration outcomes and repair the installed-wheel envd probe

Status: implemented

## Problem

The guide repeated the same raw HTTP comparison in seven method rows. The contributor probe used a removed preview type and assumed one receipt shape for two artifacts both numbered 0.0.1.

## Decision

Explain exact-status comparisons once and keep each method’s actual success values. Bind the preview public result and construct the target test receipt with the fields of the installed artifact. Remove the unreferenced navigation page.

## API design

The published Python method names and resource models on this branch keep their existing signatures. The live worker forwards the HTTP status observed on the current-service create.

## Alternatives considered

Dispatching only by the version string conflates two different target receipt models. A single check for the known receipt field suffices inside the contributor test.

## Dependencies

The worker uses the installed SDK, the existing E2B runtime and the disposable instance supplied to it.

## Test strategy

Compare the two-column guide, compile its examples, exercise both calling modes of the worker and verify instance file contents and resource deletion.

## Acceptance criteria

The migration guide retains the observed output, and the probe can bind each of the three actual artifacts. [Verification](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/0a8b6f5a6ec1e12759470820954b98c272433205/.agents/evidence/verify/2026-12-07-migration-harness-cleanup.md).
