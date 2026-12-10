# Public SDK documentation

Status: implemented

## Problem

The two branches used the same front page. A new user had to find the source, distinguish credentials, and determine whether the endpoint supported the example. The package description linked to files using checkout-relative paths.

## Decision

Document the installed branch first in Chinese and English. Start with a source install, a local version check and the read-only Team list. Use the branch's own guides and the repository issue tracker as package links. Describe the license status recorded by the project.

## API Design

The 0.0.1rc0 runtime and its public method signatures are unchanged. The guide describes Team-key Sandbox control and RAM for native POP operations.

## Alternatives considered

A single guide with interleaved examples let users copy credential parameters or import a class from another distribution. The migration guide remains the comparison between branches.

## Dependencies

Install from the public repository. The Team example needs permission to call `sandbox:ListTeams`. The maintainer must confirm the project's license before licensing terms can be published.

## Test Strategy

Check both languages against the wheel metadata, test source installation, execute the exact Team example on the current service and run the locked test suite from outside the checkout.

## Acceptance criteria

A new reader can select the branch, import the expected distribution, and locate the applicable examples and contribution steps. [Verification](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/299b313e050566987d5028d4df3d6b16475ebc17/.agents/evidence/verify/2026-12-02-public-documentation.md)
