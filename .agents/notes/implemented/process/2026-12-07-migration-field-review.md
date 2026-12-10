# Describe upgrades by changed Python fields

Status: implemented

## Problem

Developers upgrading needed to tell which code to change, including fields present in both signatures that preview requires them to omit.

## Decision

Organize the guide by method. List new, removed and changed inputs or outputs with their names, types, allowed values and presence requirements. Put shared pagination and result conventions in one place.

## API design

The guide describes the aligned preview and the December candidate. The package contract is unchanged by this documentation update.

## Alternatives considered

Repeating full unchanged signatures for both versions obscures the changes a caller must make.

## Dependencies

The supplied December OpenAPI, installed preview and candidate SDKs, and their public response models.

## Test strategy

Compare all resource operations, exercise the changed input and response cases on both packages, verify snippets and check the currently hosted endpoint separately.

## Acceptance criteria

The guide identifies changed values, removed keywords, optional data, conditional return fields and changed permissions. The [review results](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/0a8b6f5a6ec1e12759470820954b98c272433205/.agents/evidence/verify/2026-12-07-migration-field-review.md) identify what remains to be verified against the December service.
