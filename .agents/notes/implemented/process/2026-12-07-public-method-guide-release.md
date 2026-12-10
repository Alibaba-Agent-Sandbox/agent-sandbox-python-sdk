# Release-branch user guides and migration by Python method

Status: implemented

## Problem

The migration rows mixed arguments, background actions and service design. The getting-started guide also released its example instance before explaining how to use its command service.

## Decision

Document the current branch’s manual connection in the data guide. The migration table describes the December candidate, so its inputs and results match that candidate and preview.

## API design

This change updates user documentation. The SDK signatures and runtime behavior are unchanged.

## Alternatives considered

A separate narrative per method repeated information that an argument, example or result attribute already gives the reader.

## Dependencies

The early release uses its own installed interface. The migration guide uses the fixed preview and December SDKs, the supplied December spec and the existing preview output.

## Test strategy

Compile examples, check generated documentation and links, and compare statements with their version's contract or recorded output.

## Acceptance criteria

Each method describes its own inputs, results and any restrictions that affect its caller. [Verification](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/0a8b6f5a6ec1e12759470820954b98c272433205/.agents/evidence/verify/2026-12-07-public-method-guide-release.md).
