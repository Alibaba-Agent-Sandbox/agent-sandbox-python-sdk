# Python and Go preview user guides

Status: implemented

## Problem

The two SDK guides sent readers to different places for the same task. The Python reference also listed arguments that a caller could not use, including snapshot parameters under API key creation.

## Decision

Use the same task index, resource order and multi-size template topics as the [Go guide](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-go-sdk/blob/main/docs/README.md). Both READMEs start from creating a sandbox, running a file and releasing the instance. Keep language-specific types, runnable examples and recorded responses with their respective methods.

The shared multi-size design also describes case-sensitive prefix filtering, continuation with the SDK cursor, and how to check the original cloud IDs after a partial deletion.

## API design

The Python reference lists the options supported by each preview operation. The configuration guide describes constructor arguments, RAM actions and their resource scope. For Key mutations, distinguish the write action from the lookup required when a caller supplies a Team. The Team Key section covers running-instance mounts. Preserve existing method links.

## Alternatives considered

Translating Go snippets into Python would overlook differences in pagination, exceptions and file streams. Each guide uses its language's public calls.

## Dependencies

The Python client determines parameter and return types. The regional Sandbox API defines the RAM action names and resource scope.

## Test strategy

Compare the method indexes, supported inputs, cross-references and language-specific calls. Run the repository documentation checks and verify the documented examples against the installed SDK.

## Acceptance criteria

Readers can use equivalent navigation in either language, trace permissions to individual tasks, and run or inspect the sample for their SDK.
