# Per-handle data-plane plugins

Status: implemented

## Problem

[Issue 184](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/issues/184) asks for a single lifecycle API for templates serving envd, other protocols or only application operations. Assuming every template provides a filesystem both misleads callers and prevents access to receipts without envd fields.

## Decision

A local, explicitly selected factory binds one data session to a successful connection. Native data methods belong to the plugin. A frozen configuration and a fresh binding for every view prevent one caller from changing another's selection. Selection never installs or imports a package by name. Plugins run as trusted application code in the caller's process.

## API Design

Use `AgentSandbox(data_plane=...)` or select a plugin on resource `create` or `connect`. Omission inherits the selection. An unconfigured client retains the original data surface. Explicit `None` returns control operations alone. The bound reconnect keeps its plugin. Each typed plugin supplies two handle subclasses and two synchronous local factories. A business connection can use a confirmed domain and a traffic credential. An envd connection gets verified service routes and its instance credential instead. Neither factory needs a Team key or the lifecycle client.

Construct data clients on first use so that plugin errors leave the remote identity available. Clean up the old session on successful reconnect, explicit local close or successful remote kill. Discard a stale reconnect after a concurrent transition. Preserve the control receipt on cleanup errors. Application-held references to previously returned native objects are independent of the current handle.

## Alternatives considered

A common file interface excludes application-only clients. Last-writer-wins method replacement makes behavior depend on installation order. A second vendor control connection can select the wrong instance or change ownership.

## Dependencies

The SDK keeps its current dependencies, including E2B for the built-in path and other existing features. [The optional E2B plugin](https://github.com/Alibaba-Agent-Sandbox/data-plane-plugin/issues/1) consumes the public extension points. Its distribution and release cycle are independent.

## Test Strategy

Exercise both modes on a scripted transport, compare exact requests, verify typing against the generated stubs and run installed wheels outside the checkout. Check disjoint methods, missing routes, failed construction, reconnect races, local close and deletion. Keep live catalog checks separate.

## Acceptance criteria

The selected handle exposes its own methods without replacing control operations. No plugin metadata reaches the cloud. Selecting another plugin on a different handle leaves the original unchanged. Data binding adds no network calls. The existing no-option usage and all other resources remain available.
