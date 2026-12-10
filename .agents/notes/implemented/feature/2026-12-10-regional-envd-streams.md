# Regional envd streams on the target SDK

Status: implemented

## Problem

On regional envd routes a long-lived E2B output stream can delay unary RPCs using the same HTTP/2 connection.

## Decision

Apply the preview SDK's regional HTTP/1.1 stream pool when binding a target data handle to an instance-specific HTTPS endpoint on the standard port. Keep unary RPCs on the original pool. A custom origin retains its upstream transport settings.

## API design

Existing sync and async commands, PTY, filesystem and process handles use this binding through the native E2B clients.

## Alternatives considered

Switching every request to HTTP/1.1 would also change unary traffic and user-selected gateways.

## Dependencies

E2B 2.51.0 provides the pool selector and Connect error adapter. Declare the compatible pyqwest dependency used to construct each stream client.

## Test strategy

Drive the native sync and async clients through the local Connect fixture. Observe the pool used by streamed and unary requests, including handling a failed stream. Exercise both regional domain patterns, a custom port, a shared gateway, a custom domain and loopback.

## Acceptance criteria

Only regional instance streams use the dedicated pool. A live command handle permits listing processes on the same SDK instance. Stream errors keep the upstream exception semantics.
