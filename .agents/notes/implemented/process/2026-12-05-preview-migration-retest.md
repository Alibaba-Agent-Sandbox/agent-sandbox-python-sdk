# Compare the tested preview with the December candidate

Status: implemented in this candidate

## Problem

The comparison identified the first aligned preview. Later cloud tests and a warm-pool decoding change affect how readers interpret the same public fields and how they test a migration. An installation instruction sent readers to an older implementation with the same version number.

## Decision

Identify the two compared sources, provide a reproducible candidate install, distinguish older package builds by their actual signatures, and keep the per-operation comparison with the destination SDK.

## API design

The public signatures are unchanged. The guide covers service-specific pagination, network replacement and append-only volume mounts, nullable warm-pool observations, protected file transfers and streaming from the application's actual network. It distinguishes hosted POP calls from a separately bound envd connection.

## Alternatives considered

The Python distribution version is shared by several source revisions. A service's successful response to a preview read cannot identify the API version served for the same operation on another route.

## Dependencies

The comparison uses preview source `5057cc3`, candidate runtime source `9aca7a5`, the supplied December contract and a regional RAM identity for a read-only probe.

## Test strategy

Compare installed control signatures and models, exercise the reader's version check and first-page read, and reconcile the cloud and local observations with the relevant artifact. [Verification](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/0a8b6f5a6ec1e12759470820954b98c272433205/.agents/evidence/verify/2026-12-05-preview-migration-retest.md)

## Acceptance criteria

Readers can identify their installed interface and find each of the 46 controls. The migration examples identify whether a value is a Python result, a transport status, a contract rule or a prior cloud observation. The December control-to-envd acceptance remains open.
