# Names on current Sandbox responses

Status: implemented

## Problem

The current service returns `templateID` on a connection receipt. A preview caller could pass `template_id` when creating the instance and read it on a detail result, but the receipt discarded the field. Other declared fields, including CPU and memory on a list entry, were accessible only through raw JSON keys. [Issue #25](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/issues/25)

## Decision

Expose the fields declared by the current Sandbox connection, detail and list protocols using their Python spellings. Preserve the case of user-defined keys and the existing dictionary of service extensions.

## API design

`sb.result.template_id`, `client_id` and `alias` come from the create or connect response. `CurrentSandboxInfo` exposes additional fields when the service includes them, including capacity, network configuration, lifecycle and mounts. Existing identity, transport, pagination and data binding continue to use their respective protocols. A missing optional field is represented by `UNSET` on the new accessors.

## Alternatives considered

Copying the requested template ID could give callers a value different from the one the service actually returned. A second detail read has different timing and permissions. Reading the original receipt preserves the observable result of that call.

## Dependencies

The preview uses the fixed E2B 2.51.0 response definitions for the current gateway. Named POP business inputs retain the names and wire locations of their individual operation contracts.

## Test strategy

Compare the installed package's bound sync and async signatures with the supplied contracts. Test partial and extended responses locally. For the live path, compare each returned attribute with the same HTTP response and independently confirm deletion of owned instances. [Verification](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/299b313e050566987d5028d4df3d6b16475ebc17/.agents/evidence/verify/2026-12-05-preview-sandbox-response-names.md)

## Acceptance criteria

The current create, connect, get and list paths expose the identifiers and resource values actually received. Existing raw dictionary lookups still work. Credentials stay out of representations and public examples.
