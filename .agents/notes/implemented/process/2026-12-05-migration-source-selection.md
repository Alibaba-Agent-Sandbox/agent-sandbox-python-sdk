# Identify the applicable migration guide

Status: implemented on the earlier 0.0.1 branch

## Problem

The release-branch guide treated obsolete preview response types as current, while the December candidate and the older branch have the same distribution version and different public methods.

## Decision

Keep the older implementation's instructions with its source, identify the current preview and include the complete December comparison on the named release branch. Show a local check that works without credentials.

## API design

There is no runtime change. The guide describes the actually returned `SandboxInfo`, `OperationSuccessResult` and nested connection on the current preview. It scopes instance-source rules to the applicable target contract.

## Alternatives considered

Using the branch name or the distribution version alone cannot distinguish the two target implementations. Assigning December behavior to the older installed client would give users invalid calls.

## Dependencies

The guide compares the earlier release source, the December candidate and the tested preview. Its 46 method rows match the detailed candidate comparison at a fixed GitHub commit.

## Test strategy

Run the same signature check on three independently installed wheels and compare the resource methods and their parameter sets. [Verification](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/0a8b6f5a6ec1e12759470820954b98c272433205/.agents/evidence/verify/2026-12-05-migration-source-selection.md)

## Acceptance criteria

Readers opening the named branch can identify which instructions and inputs apply to their installed SDK and read all 46 December method comparisons directly from the branch. No earlier or unverified target cloud path is described as successful.
