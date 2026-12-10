# Return fields in the preview method handbook

Status: implemented

## Problem

The return description for an instance detail named four attributes. It did not tell a caller which other attributes were available or which could be missing.

## Decision

Place the complete instance detail table at the method. For other structured results, link each method to the field tables for its resource, page, item, stream or handle. Retain the recorded example output.

## API design

The descriptions follow the public Python objects and the values each preview operation can actually supply. The methods and return types are unchanged.

## Alternatives considered

A field list without types and presence rules loses the distinction between an absent value, a nullable field and an empty acknowledgement. Repeating entire model trees at every call obscures method-specific differences.

## Dependencies

The preview adapters and public models, the locked E2B 2.51.0 data objects, and the existing per-method observations.

## Test strategy

Compare the field tables with the SDK and fixed E2B source, render the Markdown, compile the examples and match the documented instance detail output to its recorded call.

## Acceptance criteria

All 92 method sections describe their returned value. The detail table lists every public instance field and its nested network and API metadata fields. [Verification](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/299b313e050566987d5028d4df3d6b16475ebc17/.agents/evidence/verify/2026-12-07-preview-return-field-tables.md).
