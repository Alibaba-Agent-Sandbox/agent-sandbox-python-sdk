# Per-handle data-plane plugins

Status: implemented

## Problem

[Issue 184](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/issues/184) asks for a single lifecycle API for templates serving envd, other protocols or only application operations. The preview merge was [reverted](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/pull/186). The extension belongs on the 0.0.1 branch. Its POP contract requires a connection envelope even for templates that offer no filesystem.

## Decision

A local, explicitly selected factory binds one data session to a successful connection. Native data methods belong to the plugin. A frozen configuration and a fresh binding for every view prevent one caller from changing another's selection. Selection never installs or imports a package by name. Plugins run as trusted application code in the caller's process.

## API Design

Use `AgentSandbox(data_plane=...)` or select a plugin on resource `create` or `connect`. Omission inherits the selection. An unconfigured client retains the original data surface. Explicit `None` returns control operations alone. The bound reconnect keeps its plugin. Each typed plugin supplies two handle subclasses and two synchronous local factories. A business connection can use a confirmed domain and a traffic credential. An envd connection gets verified service routes and its instance credential instead. Neither factory receives cloud credentials or the lifecycle client. Keep the target POP response requirements and the existing checks on instance ID, Team, origin and route. Only envd paths use the bounded health read when a version is unavailable. Pass the resolved version into the plugin before the first data access.

Construct data clients on first use so that plugin errors leave the remote identity available. Clean up the old session on successful reconnect, explicit local close or successful remote kill. Discard a stale reconnect after a concurrent transition. Preserve the control receipt on cleanup errors. Application-held references to previously returned native objects are independent of the current handle.

## Alternatives considered

A common file interface excludes application-only clients. Last-writer-wins method replacement makes behavior depend on installation order. A second vendor control connection can select the wrong instance or change ownership.

## Dependencies

The SDK keeps its current dependencies, including E2B for the built-in path and other existing features. [The optional E2B plugin](https://github.com/Alibaba-Agent-Sandbox/data-plane-plugin/issues/1) consumes the public extension points. Its distribution and release cycle are independent.

## Test Strategy

Exercise both modes on a scripted transport, compare exact requests, verify typing against the generated stubs and run installed wheels outside the checkout. Check disjoint methods, missing routes, failed construction, reconnect races, local close and deletion. Keep live catalog checks separate.

## Acceptance criteria

The selected handle exposes its own methods without replacing control operations. No plugin metadata reaches the cloud. Selecting another plugin on a different handle leaves the original unchanged. Business-only and control-only selections skip envd discovery. The envd selection keeps the existing version discovery behavior. The existing no-option usage and all other resources remain available.
