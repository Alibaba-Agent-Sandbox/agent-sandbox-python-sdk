# December SDK user guide by method, argument and result

Status: implemented

## Problem

Create-method descriptions included instructions for a different operation and repeated service details already covered by the parameter table.

## Decision

Keep each change under the method it affects. Preserve the input tables, nested types, output examples, error handling, and resource cleanup. Generate the control reference from the edited renderer.

## API design

This change updates user documentation. The SDK signatures and runtime behavior are unchanged.

## Alternatives considered

A separate narrative per method repeated information that an argument, example or result attribute already gives the reader.

## Dependencies

The December projection, both sets of Python declarations, previously captured preview results and the fixed candidate wheel.

## Test strategy

Compile examples, check generated documentation and links, and compare statements with their version's contract or recorded output.

## Acceptance criteria

Each method describes its own inputs, results and any restrictions that affect its caller. [Verification](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/0a8b6f5a6ec1e12759470820954b98c272433205/.agents/evidence/verify/2026-12-07-public-method-guide-target.md).
