# Control-only Python SDK

Status: implemented

## Problem

[SDK issue 188](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/issues/188) identifies duplicate E2B implementations. The previous default and unused imports still installed a protocol stack for control-only applications.

## Decision

This supersedes the built-in default in the [original selection decision](2026-12-23-python-data-plane.md) for 0.0.1. An unconfigured client exposes management operations and connection facts. A single trusted plugin supplies the business surface on each selected handle. Installing packages never selects a plugin.

## API Design

Client defaults, explicit create or connect choices and a per-call None select the handle. Bound reconnect retains its selection. Optional preparation may refine the service version after POP success. The preparation hook sees the effective request timeout for that call. A bound reconnect keeps the original timeout for future data operations. Local views skip preparation. A failed preparation preserves the control receipt. A cancelled preparation carries the instance and request identity. Only the requested credential is provided to a plugin constructor on a trusted route.

## Alternatives considered

Lazy imports still leave the lifecycle of a duplicated protocol implementation tied to the host. Automatic package detection would let dependency changes change the public methods of existing applications.

## Dependencies

The [E2B package](https://github.com/Alibaba-Agent-Sandbox/data-plane-plugin/issues/4) owns its own dependencies. The host retains POP models including receipt fields, port resolution, template readiness commands and platform metrics with their separate authorization requirements. FileContent reads local inputs. No guest library is needed for these operations.

## Test Strategy

Install only the host and exercise both synchronous and asynchronous control calls. In a separate environment exercise plugin selection, overrides, failed preparation, HTTP and streaming behavior. Compare the public methods and connection options with the paired Go reference on a temporary copy of its verifier.

## Acceptance criteria

The clean wheel has no E2B dependency, exports, discovery or implicit data capabilities. The same defaults hold with the plugin installed. A reports-only plugin requires neither files nor commands. A selected E2B implementation preserves the native methods. No selection or hook options enter POP requests.
