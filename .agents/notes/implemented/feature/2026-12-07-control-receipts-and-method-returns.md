# Control receipt values and method return documentation

Status: implemented

## Problem

Reading the same optional receipt attribute could produce a string, `None` or `UNSET` depending on the method. Some method entries required a second lookup to find the returned fields. [Issue 60](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/issues/60).

## Decision

For a successful response that declares an optional `code`, `message` or `request_id`, return `None` when no value is available. Preserve valid body strings, including a permitted empty string. Look up a request ID in the response headers only if the body omits the field.

## API design

In the December contract, seven typed page envelopes declare optional receipt strings. The other 26 typed success envelopes that declare these attributes require them. Validate required response bodies before applying any header fallback. SnapshotPage has no such attributes. The reference generator renders complete output paths at each of the 46 methods, including pages, projected resources and sandbox handles. Both final-recipe helpers document their return at the method. The two-column upgrade table names changes in value guarantees.

## Alternatives considered

An empty string would make an omitted value indistinguishable from a returned empty string. Adding synthetic keys to an empty acknowledgement would also change dictionary comparisons and serialization. Keep model-specific business fields and required-body validation.

## Dependencies

The public response models and their generators, the selected control API contract, and the locked SDK transport. This change adds no dependencies.

## Test strategy

Check attribute access in both call modes, the distinction between a dictionary key and an attribute, missing values, and precedence when both a header and a body ID are present. Verify the built wheel from outside the source directory. Check the rendered method and migration references relevant to this branch.

## Acceptance criteria

A caller can read the three existing attributes directly. Business fields retain their own omission rules. A required body field still has to pass response validation. Method documentation agrees with the installed model. [Verification](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/0a8b6f5a6ec1e12759470820954b98c272433205/.agents/evidence/verify/2026-12-07-control-receipts-and-method-returns.md).
