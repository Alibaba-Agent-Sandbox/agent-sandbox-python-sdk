# Preview usage and release review

Status: implemented

## Problem

A reader needed runnable calls and recognizable results. Earlier successful checks used different wheels and environments, leaving the production status unclear.

## Decision

Use the packaged README and the actual method results. Keep package identity and failed steps in the engineering evidence. Write the public pages around creating a sandbox, running work, and reading returned Python objects.

## API design

This change updates documentation. Inputs and runtime behavior match the preview source at `b8201b5`.

## Alternatives considered

Combining successful cases from different packages or locations would hide failures faced by workstation users.

## Dependencies

Hangzhou Express, separate RAM and Team credentials, E2B 2.51.0 and second-generation envd 0.6.1.

## Test strategy

Install the final wheel outside the repository. Exercise control and data methods, use a second client for resource or byte checks, compare the same instance from both locations, and execute the local handbook examples.

## Acceptance criteria

The [method results and limitations](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/299b313e050566987d5028d4df3d6b16475ebc17/.agents/evidence/verify/2026-12-07-preview-release-readiness.md) distinguish positive calls, observed errors, earlier first-generation evidence and local helpers. Release requires successful private TCP access and reliable workstation operations.
