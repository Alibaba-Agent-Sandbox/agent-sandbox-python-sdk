# Preview documentation for a hosted service

Status: implemented

## Problem

The public README directed Express users to choose a branch based on a control API deployment. The Chinese README also served as the package description. The public status guide illustrated filters the preview client rejects.

## Decision

Describe how a Python developer accesses the Alibaba Cloud hosted Express service. Keep the preview's READMEs, examples, configuration, status filters and method reference specific to the user's installed SDK. Keep release comparisons with the release a user is upgrading to.

## API design

The preview still uses RAM for native POP operations and a Team API key for the seven Sandbox controls. Diagnostics explain the local limitation at the call site. Exception types, operation IDs, signatures and service requests keep their existing behavior.

## Alternatives considered

Deleting just the line from the Chinese README would leave the English guide, the status example and the public two-version comparison in circulation. Retiring the comparison on this branch while retaining the Team Key and native POP instructions gives existing users a usable reference.

## Dependencies

Hatch reads the Chinese README for both distributions. The source distribution includes the build inputs, user guides, examples and runnable tests. The repository retains contributor material, design sources and historical evidence.

## Test strategy

Review public navigation, compare the built descriptions with the README, run the installed wheel tests from the source archive and exercise the documented state filter against Express.

## Acceptance criteria

The preview guides lead to its own API reference and examples. The status example uses a supported filter. Both built distributions carry the same corrected description. [Verification](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/299b313e050566987d5028d4df3d6b16475ebc17/.agents/evidence/verify/2026-12-04-preview-public-guides.md)
