# Document inputs that work in the preview

Status: implemented

## Problem

The preview reference listed arguments such as `Sandbox.create(idle_timeout=...)` with an instruction to omit them. The required column also contained default values and restrictions specific to asynchronous calls.

## Decision

List the parameters a caller can use with each method. Mark each required or optional. Put choices shared by several fields next to the table. Show defaults, accepted values and calling modes in the description.

## API design

The Python signatures, cloud requests and returned objects retain their existing contracts. A parameter accepted only as an ineffective placeholder does not belong in a list of configurable values. Field names inside a dictionary belong in its description or input type.

## Alternatives considered

Labeling every optional keyword in the Python signature as usable would include values the preview adapter rejects.

## Dependencies

The preview adapters, the compiled POP contracts and the pinned E2B Python package determine valid inputs for this release.

## Test strategy

Compare the tables with the bound Python methods. Run accepted and rejected inputs through the actual client validators. Compare the example and output tables with the preceding revision.

## Acceptance criteria

The preview guide lists usable inputs, distinguishes conditional choices and preserves the existing examples and results. See the [verification record](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/299b313e050566987d5028d4df3d6b16475ebc17/.agents/evidence/verify/2026-12-08-preview-supported-parameters.md).
