# Use the returned Sandbox for data operations at a recognized regional service

## Problem

The December control response supplies the instance domain and token but does not declare envdVersion. A caller with a standard regional endpoint previously had to supply a version and rebuild the handle before the first file or command call.

## Decision

Following a successful create or connect with matching identity, read the version once from that instance's authenticated HTTPS health response. Bind E2B using the observed version. Preserve the successful control result when data discovery cannot complete.

## API design

Control signatures and native file, command, PTY and handle signatures remain the same. Discover the standard same-region instance route only. Send just the instance token to the health endpoint, do not follow redirects, bound the read, and use the newly returned token on each reconnect. Support canonical version strings and the one verified vendor build spelling. Custom endpoints and unrecognized or missing versions can still use explicit connection information. No discovery failure causes a second cloud create or connect.

## Alternatives considered

The control API does not promise a version. A guessed version could enable features unsupported by older envd. Raising a creation error when only the data service was unreachable would hide the handle of a resource already created. Converting all instance lookup errors to termination would obscure permission and transient errors.

## Dependencies

Python E2B 2.51.0, the supplied December control contract and the actual Hangzhou second-generation instance health response. The package continues to use its existing HTTP and credentials dependencies.

## Test strategy

Use installed wheels on two Python versions. Test recognized and unknown endpoints, version spelling, authentication isolation, failed/redirected health requests, old version gates and reconnect. Use a real Hangzhou instance for files/commands with the target response supplied locally, and query the actual regional POP API separately. The opt-in live target script writes a file using the create result and reads it from the reconnected handle.

## Acceptance criteria

Callers can use the normal Sandbox data methods when the returned connection can be verified, and they retain their control handle otherwise. Real deployment acceptance requires a successful target POP create/connect and subsequent data calls through the same public handle. [Verification](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/0a8b6f5a6ec1e12759470820954b98c272433205/.agents/evidence/verify/2026-12-07-gen2-candidate-connection.md).
