# Verify shared public names and preview migration

Status: implemented in this source branch

## Problem

The earlier migration guide described public Python keywords that belonged to the former preview implementation. The input converter also accepted undeclared keys in some otherwise structured nested records. A misspelled access-list field could reach the service.

## Decision

Use the supplied December schema's snake_case business names on both branches. Reject undeclared fields of a typed record before sending a request. Keep arbitrary keys in schema-defined free dictionaries such as environment variables, user metadata and headers. [Issue 27](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/issues/27)

## API design

All exposed controls have the same bound resource method, business parameter order, defaults, nested input model, result class and result-field names across the candidate and the aligned preview. A preview response may expose `UNSET` for a required field absent on its current transport. The migration guide lists each operation's inputs, wire path, return and credential/behavior differences. The candidate quickstart installs from the candidate source, creates a Sandbox from a ready template, binds the confirmed data route, and releases the instance.

## Alternatives considered

Silently forwarding an unknown name would let a misspelled binding pass local validation and leave its effect to the server. Recursively converting arbitrary keys would change environment variable names and application metadata. Structured records and free maps use their individual schema definitions.

## Dependencies

This branch uses the public December OpenAPI and a regional endpoint that recognizes `2026-12-15`. Preview continues to use current POP and Team-key endpoints.

## Test strategy

Compare independently installed artifacts, reject a misspelled nested field in both modes, and preserve user-chosen case in free maps. Check the original OpenAPI projection, generated classes, the method guide and a signed regional read. [Verification](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/0a8b6f5a6ec1e12759470820954b98c272433205/.agents/evidence/verify/2026-12-05-canonical-migration.md)

## Acceptance criteria

All public business signatures and nested names match the supplied contract. The migration guide describes the aligned preview, explains differences in service behavior, and makes the status of the target regional API explicit.
