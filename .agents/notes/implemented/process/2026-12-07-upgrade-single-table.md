# Publish the December migration guide as a single table

Status: implemented

## Problem

The released guide split changes for a single call across multiple tables. Readers had to look up a method in several places to compare its inputs and outputs.

## Decision

Use one row per changed Python entry point. Put added or removed keywords, allowed values, returned fields and applicable permissions in the second column.

## API design

The comparison describes the current-service preview and the December candidate. Inputs, response models and runtime behavior are unchanged.

## Alternatives considered

A separate reference for each input and return model remains appropriate in the method handbook. The migration page lists only differences.

## Dependencies

The preview and December SDK sources, the supplied December contract and the existing per-method comparison.

## Test strategy

Check the method set and the rendered table, compare the two copies byte for byte and run the branch documentation checks.

## Acceptance criteria

The two destination branches carry the same guide. Every changed method has one row. [Verification](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/0a8b6f5a6ec1e12759470820954b98c272433205/.agents/evidence/verify/2026-12-07-upgrade-single-table.md).
