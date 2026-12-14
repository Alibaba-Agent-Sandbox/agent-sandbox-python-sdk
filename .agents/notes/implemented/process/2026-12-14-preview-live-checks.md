# Preview release checks

Status: implemented

## Problem

A fresh checkout lacked several live scenarios. Successful test collection or an exit code alone could hide unselected data cases and omitted lifecycle checks.

## Decision

Keep the business assertions in the individual drivers. Run them from an installed wheel and compare the results with the selected suites. Check both directions, expected data methods and handle applicability, ownership, readback and cleanup. A private network or storage scenario needs the corresponding fixture. Key writes require explicit authorization.

## API design

The runner and fixtures are test utilities. They introduce no SDK API, local cache or replay of cloud mutations. The lifecycle check refreshes the query for the newest terminal record because a record can become visible ahead of an existing cursor. It still requires the same instance, marker and state plus independent verification of deletion.

## Alternatives considered

A single workstation script would leave other maintainers unable to reproduce the cases. Ordinary pytest runs must remain usable without paid cloud resources. Keep cloud checks separate from offline negative controls.

## Dependencies

Use the installed preview wheel, pytest for profiles and the [fixtures listed with the tests](../../../../tests/README.md). Each credential belongs to the test operator. The HTTP fixture in the guest checks the MCP helpers without assuming a hosted MCP service.

## Test strategy

Distinguish the requested Git branch by content and name. Observe separate proxy and origin listeners. Use a longer expiration than creation for the timeout update. Exercise skipped, failed and missing results, wrong credentials, partial cleanup and unauthorized Key operations.

## Acceptance criteria

A selected suite requires successful checks and cleanup in both modes. Report incomplete, skipped and refused scenarios separately. Keep execution reports outside the checkout.
