# Template reads with a custom HTTP timeout

Status: implemented

## Problem

The default template read policy could sleep past the HTTP timeout configured on an injected client. A second response then hid the original throttling error and request ID.

## Decision

Use the same retry window for default template reads and explicitly configured retries. An explicit request timeout takes precedence. Otherwise an injected client applies only to its own origin. Keep the existing POP read timeout when no matching HTTP client is configured.

## API design

No public method or model changes. The first request retains its HTTP phase limits. Wait only when another attempt fits within the remaining retry window. Writes and retry counts are unchanged.

## Alternatives considered

Applying an injected Team gateway timeout to all regional reads would change calls to an unrelated origin. Removing template retries would change the default transient error policy.

## Dependencies

Use the selected synchronous or asynchronous HTTPX client's existing timeout settings.

## Test strategy

Use a loopback server that throttles the first request and denies any second request. Exercise template detail and listing in both calling modes with a read timeout shorter than the advertised delay.

## Acceptance criteria

The caller receives the initial HTTP 429 and its request ID. No second request reaches the server.
