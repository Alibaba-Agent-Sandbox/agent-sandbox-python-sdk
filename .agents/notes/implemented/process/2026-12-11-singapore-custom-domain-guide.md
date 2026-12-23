# Singapore custom domain examples

Status: implemented

## Problem

The Python method guide showed a domain creation request without a certificate name and gave no successful binding example.

## Decision

Use a named certificate, wildcard domain, description and the platform's default TLS settings in the [method guide](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/v0.0.1-preview.1/docs/custom-domain.md). Pair each of the five methods with its Python response and request ID from Singapore, with identifying values redacted.

## API design

The regional service returns a control hostname for the supplied wildcard. Show both names and how the caller can use the public result and pagination metadata.

## Alternatives considered

A request using only a TLS minimum leaves cipher selection implicit in a partial configuration. Passing a complete custom TLS configuration is optional for applications with specific protocol requirements.

## Dependencies

The regional Sandbox/2026-08-20 service requires the caller's CNAME records and a certificate that covers the wildcard.

## Test strategy

Use the installed wheel's synchronous and asynchronous resources to create, list, read, update and delete the binding. Read the changed description and confirm removal through a fresh lookup and the list.

## Acceptance criteria

Each method shows how to read its result, HTTP status and request ID. Both Python call modes exercise the live resource. [Tracking issue](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/issues/126)
