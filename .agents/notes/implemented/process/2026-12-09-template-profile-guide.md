# Template IDs and size configuration

Status: implemented

## Problem

An earlier diagram still showed a client using an external template registry. It obscured which template an ID deletes and what Sandbox creation returns. The guide gave the file format without showing how to set its path.

## Decision

Describe deletion from the input ID, illustrate a single instance launch and give a working JSON and shell example in the [guide](../../../../docs/template-profiles.md) and [shared design](../../../design/多规格模板与批量操作设计.md).

## API design

The two cloud tags identify which templates were created together. A single template with a similar name is deleted by its own ID. A successful launch returns a Sandbox with the new instance ID and, when the SDK resolved the sizes, the default template ID.

## Alternatives considered

Inferring membership from a name would also match independently created templates. Exposing the selected size as the default template ID would change the meaning of a subsequent launch with that ID.

## Dependencies

The SDK reads the optional JSON file when creating a multi-size template and reads the Team's templates for later size selection and deletion.

## Test strategy

Compare the synchronous and asynchronous installed SDK with the guide, including first-read errors and a deletion by a non-default ID.

## Acceptance criteria

The guide explains what gets deleted, which ID a successful launch returns and how to add a size without changing existing templates. See [verification](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/299b313e050566987d5028d4df3d6b16475ebc17/.agents/evidence/verify/2026-12-09-template-profile-guide.md).
