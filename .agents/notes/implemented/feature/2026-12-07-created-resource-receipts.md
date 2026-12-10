# Accept resource representations returned with HTTP Created

Status: implemented

## Problem

The December contract decoder rejected a valid resource returned with HTTP 201 when the operation declared its representation under HTTP 200. A client exception after a successful create can prompt a duplicate write.

## Decision

For the eight resource create operations and Sandbox connect, decode a 201 representation against the operation's 200 schema when no separate 201 schema is declared. Preserve the received status and headers on every parsed object. Never replay the operation to get a different status.

## API design

Both Python modes retain their usual resource, result or Sandbox handle. The same required fields, scope checks on bound handles and field types apply to both success statuses. An unrecognized success status or malformed representation raises `CloudResponseContractError`. A service rejection retains its actual error information.

## Alternatives considered

Accepting every 2xx response would allow a receipt for pending work or an empty body to be mistaken for a resource. Changing service status metadata to 200 would discard the outcome observed by the caller.

## Dependencies

The operation-specific response schemas are generated from the December source. They remain unchanged. The change does not affect endpoint selection or credentials.

## Test strategy

Exercise every affected method through signed local HTTP in both modes, including status metadata and actual return fields. Check malformed or pending creates separately. Probe the deployed API version using a read-only call.

## Acceptance criteria

A valid 200 or 201 representation returns the correct Python resource after one request. An empty, incomplete, rejected or pending response cannot provide an invented resource. Cloud behavior requires a service offering the December API. [Verification](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/0a8b6f5a6ec1e12759470820954b98c272433205/.agents/evidence/verify/2026-12-07-created-resource-receipts.md)
