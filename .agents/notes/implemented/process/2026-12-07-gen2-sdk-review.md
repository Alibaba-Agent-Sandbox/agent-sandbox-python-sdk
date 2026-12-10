# Review the public preview against real second-generation use

## Problem

The current POP catalog and the public December contract have different resource and parameter sets. Passing only the installed package tests previously hid missing positive cloud coverage. Readers also saw wire status codes, internal response vocabulary and first-generation examples while trying to use a second-generation instance.

## Decision

Audit each package entry point against the independent REST catalog, the supplied schema and the pinned E2B package. Use business assertions on an installed wheel and document actual Python inputs and observed outputs. Preserve the region, client location, returned values, error and cleanup evidence for each run.

## API design

There are 46 control methods, 25 native data methods and 21 auxiliary methods. The public control input names are derived from the supplied contract. There are no additional generation-one switches or aliases. Normal create/connect returns the handle used for commands, files and PTY. Missing and explicitly terminated records are both valid reasons to stop polling. A service error and an actually absent resource have different consequences for cleanup.

## Alternatives considered

Deleting a Team on the strength of a cached empty list does not establish that the known ID is gone. An unmet entitlement, a local unsupported-option error or a method blocked during setup cannot establish a successful operation. The tests distinguish these outcomes and preserve older failures.

## Dependencies

The published catalog for Sandbox/2026-08-20, the supplied December OpenAPI, fixed E2B 2.51.0, and second-generation Express envd 0.6.1. The tables of internal envd routes are archived with engineering evidence.

## Test strategy

Use temporary owned resources. Verify template and quota updates by reading the modified values. Restore a named snapshot to a different instance and compare bytes. Exercise both explicit Team Key and RAM lookup/opt-in creation. Run data cases from the target region and the workstation with per-case outcomes. Exercise the exact documented helper examples and check all the method links.

## Acceptance criteria

A reader can locate every method, its parameters, Python result and applicable limitations. A change to the official POP catalog can be detected. A positive cloud claim has a successful operation and an observable effect for the named environment. Cross-location production gaps and account-specific denials remain visible. [Full review](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/299b313e050566987d5028d4df3d6b16475ebc17/.agents/evidence/verify/2026-12-07-gen2-sdk-review.md).
