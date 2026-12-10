# Simplify the preview POP signer and model conversion

Status: implemented

## Problem

The signer included a canonicalization path for repeated keys, although the preview query encoder produces one value per key. The generated reverse-name table duplicated the snake-case rule for all 189 entries.

## Decision

Give the official signer the encoded query mapping. Use the existing snake-case rule after checking model membership. Remove the duplicate recipe type check and the unreferenced guide index.

## API design

Public control parameters, authorization, encoded query values, error types, model fields and E2B methods retain their existing contracts.

## Alternatives considered

The December state filter and the earlier POP acronym exceptions have different contracts. Removing signing or conversion logic across all APIs would lose behavior.

## Dependencies

The existing locked Alibaba Cloud and E2B libraries are sufficient.

## Test strategy

Compare signed bytes and field names, exercise the installed wheel and run the changed signer and envd binding against the hosted service.

## Acceptance criteria

Existing callers obtain equivalent requests and results. The contributor probe accepts the current preview and both same-number target artifacts. [Verification](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/299b313e050566987d5028d4df3d6b16475ebc17/.agents/evidence/verify/2026-12-07-preview-control-cleanup.md).
