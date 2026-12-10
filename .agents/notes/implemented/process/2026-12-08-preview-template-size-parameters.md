# Preview template sizing and sandbox pause settings

Status: implemented

## Problem

The preview method guide named the runtime configuration without giving the CPU and memory fields beside the template methods. The sandbox arguments left the link between expiry, full pause and automatic resume implicit.

## Decision

Describe accepted values and defaults where each method is called. Keep multi-size selection in its design proposal until the client supports it.

## API design

Preview applies CPU and memory to a single template through `runtime_config`. The launch method takes the template's size. Expiry, automatic wake-up, manual pause and explicit reconnection each have their own arguments.

## Alternatives considered

A second parameter catalog would make readers look up the same call twice.

## Dependencies

The preview resource signatures, request adapters and existing second-generation template examples.

## Test strategy

Check the original and projected fields, the synchronous and asynchronous signatures, and the existing example inputs and outputs.

## Acceptance criteria

The five method entries give the current arguments and their limits. [Verification](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/299b313e050566987d5028d4df3d6b16475ebc17/.agents/evidence/verify/2026-12-08-preview-template-size-parameters.md).
