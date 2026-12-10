# Preview method acceptance against the installed wheel

Status: implemented

## Problem

The preview method guide included observations from several artifacts. The current wheel had only repeated reads, while the live pool, control writes and envd workflows needed direct verification.

## Decision

Use the exact installed wheel and the ordinary SDK entry points. Link each method's usage to observations for that artifact, recording the service, calling mode and client location. Keep separate records of earlier attempts, configured capacity, actual readiness, service rejections, local version checks and untested operations.

## API Design

The user reference describes the observed responses, instance and template requirements, and behavior of protected file URLs and network settings.

## Alternatives considered

Reusing results from an older wheel would miss changes in the client and models. Counting a successful pool update alone would leave its actual ready capacity unknown.

## Dependencies

The current preview wheel, the pinned base E2B client, an authorized Hangzhou Team and dedicated disposable resources supplied the runtime checks. The opt-in credential probe targets newly created test Teams. Its real API Key write acceptance requires separate authorization for long-lived credentials.

## Test Strategy

Check control writes through a separate read or business effect and confirm deletion independently. Exercise the installed package's E2B operations in both modes. Use real local inputs for local-only conversions. Verify the new cache and warm-pool probes on exclusive templates, and verify the envd health check against observed HTTP responses. The data probe accepts a template ID so a maintainer can repeat it from either client location.

## Acceptance criteria

The [per-method record](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/299b313e050566987d5028d4df3d6b16475ebc17/.agents/evidence/verify/2026-12-03-preview-method-retest.md) identifies the installation, the observable effect for each method and remaining production conditions. A missing permission or unsupported runtime option stays visible.
