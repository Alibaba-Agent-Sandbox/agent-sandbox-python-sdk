# Inputs and observed outputs for the preview method guide

Status: implemented

## Problem

Several examples reconstructed values from earlier assertions or printed only type names. Readers could not see the entries in a process listing or the fields returned by a write. The two READMEs fetched the developer-group QR image from its original upload host.

## Decision

Place runnable Python input next to its actual printed output. Use public attributes for business fields. Display list elements, empty values, native objects and exceptions from the call site. Keep the original QR bytes in the repository.

## API design

The public SDK contract stays at the preview version. The live Key probe captures selected fields from each successful mutation, then verifies access and cleanup. It retains its existing confirmation for signing, rotating and revoking long-lived credentials.

## Alternatives considered

Some result objects display only a memory address. Dumping every attribute can disclose tokens. The guide prints named public fields when available. For local recipe objects it shows the Python representation with the address redacted and demonstrates the returned object's identity.

## Dependencies

The installed preview wheel, locked E2B SDK and Hangzhou service supply the examples. The resource tests operate on owned fixtures. The QR image can be read directly from a clone.

## Test strategy

Capture the output at the call site and compare it with the guide. Verify cloud resource identity and cleanup separately. Compare package contents after the README change, run installed-wheel tests and check both invitation links.

## Acceptance criteria

Each observed method has usable input and literal output. Restricted operations show the actual exception. Methods without a successful authorized response stay open in the method record. [Verification](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/299b313e050566987d5028d4df3d6b16475ebc17/.agents/evidence/verify/2026-12-04-preview-method-io.md)
