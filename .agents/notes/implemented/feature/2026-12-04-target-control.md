# Adopt the supplied December control contract on the target branch

Status: implemented

## Problem

The 0.0.1 source combined native 2026-08-20 operations with a 13-operation draft. The new service file versions the full control API, renames fields, changes Team scope and defines which operations a public SDK should expose.

## Decision

Compile the supplied 2026-12-15 operation contracts on the 0.0.1 branch. Keep a public schema projection which reproduces the generated code in a standalone checkout. Preserve the source digest and keep internal backend definitions out of the public repository.

## API design

Use the 51 exposed POP actions with signed RAM credentials, their exact names on the wire and snake_case business arguments. Preserve response envelopes or existing documented SDK projections, cursor semantics and the scope of each credentials layer. Both instance types continue to use base E2B 2.51.0. The target connection response lacks a runtime version and verified envd endpoint. Data access requires the caller's confirmed instance connection details.

Validate the declared scalar formats and the field combinations that the submitted request can establish. Preserve service defaults, per-Team authorization, runtime state and deployment-specific restrictions at the service. For the four ApiKey source fields whose descriptions explicitly accept null, retain the documented null behavior on input. [Per-method parameter review](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/0a8b6f5a6ec1e12759470820954b98c272433205/.agents/evidence/verify/2026-12-04-pop-parameter-review.md)

## Alternatives considered

Reusing older native operations for the apparently unchanged resources would sign the wrong POP version. Exposing all 57 actions would expose six operations the service explicitly excludes. An automatic preview fallback would change resource ownership, permissions and write semantics.

## Dependencies

The package uses the locked Python dependencies and Apache-2.0 license. The private input, the preview checkout and the CLI are unnecessary to install, import or regenerate the target client from this release's public projection.

## Test strategy

Compare the original projection and generated code, check public signatures and installed wheel behavior, exercise each action synchronously and asynchronously against an independent HTTP responder, and run signed calls against the available Alibaba Cloud endpoint. Separate the cloud rejection, data-plane observations and local contracts in the verification record.

## Acceptance criteria

Every exposed action is reachable through both public variants; every excluded action stays outside the SDK. Fields, validation, signing, response handling and the standalone migration reference use the December contract. Production qualification requires a serving target deployment, per-method cloud observations and owned-resource cleanup. [Method acceptance](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/issues/5)
