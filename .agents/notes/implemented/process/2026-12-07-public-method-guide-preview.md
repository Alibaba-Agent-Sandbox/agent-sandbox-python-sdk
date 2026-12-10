# Preview guides for method arguments and results

Status: implemented

## Problem

Several examples focused on successful HTTP status codes. The snapshot restore walkthrough also wrote its file after capturing the snapshot in the preceding example.

## Decision

Show observable Python fields and errors, preserve the recorded outputs or exact field selections, and give the restore example its own write-before-snapshot sequence. Keep account and version restrictions with the affected parameter.

## API design

This change updates user documentation. The SDK signatures and runtime behavior are unchanged.

## Alternatives considered

A separate narrative per method repeated information that an argument, example or result attribute already gives the reader.

## Dependencies

Main’s locked SDK, its recorded per-operation results and the existing second-generation restore example.

## Test strategy

Compile examples, check generated documentation and links, and compare statements with their version's contract or recorded output.

## Acceptance criteria

Each method describes its own inputs, results and any restrictions that affect its caller. [Verification](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/299b313e050566987d5028d4df3d6b16475ebc17/.agents/evidence/verify/2026-12-07-public-method-guide-preview.md).
