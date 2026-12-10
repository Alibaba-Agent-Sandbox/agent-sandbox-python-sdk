# Apache-2.0 for the preview SDK

Status: implemented

## Problem

The project owner chose Apache-2.0. Both READMEs still said the project had no declared license. The source tree and distribution metadata also lacked the declaration.

## Decision

Include the official Apache License 2.0 text as `LICENSE`, link it from both READMEs and set the SPDX expression and license file in `pyproject.toml`.

## API design

Distribution metadata exposes `License-Expression: Apache-2.0` and `License-File: LICENSE`. Python applications and package indexes can read these fields without parsing the README.

## Alternatives considered

A README link alone would leave a consumer of either Python archive without machine-readable terms.

## Dependencies

The pinned Hatchling build backend supports PEP 639 metadata. The canonical text comes from the [Apache Software Foundation](https://www.apache.org/licenses/LICENSE-2.0.txt).

## Test strategy

Compare both archives' license files with the official bytes. Parse both sets of Core Metadata headers and verify the installed wheel on the two Python versions used in CI.

## Acceptance criteria

Both language editions link to the same license. The sdist and wheel contain the official terms and declare the same SPDX expression and file. [Verification](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/299b313e050566987d5028d4df3d6b16475ebc17/.agents/evidence/verify/2026-12-04-preview-distribution-license.md)
