# Multi-size error handling and example

Status: implemented

## Problem

The executable example still imported an exception removed when template operations adopted a single public failure. Its instructions also referred to per-size failure details. Private member records continued to copy error fields that callers could no longer read.

## Decision

Use `TemplateOperationError.template_id` when available, retain the chained exception and leave uncertain resources available for inspection. Remove unused error copies and retain the fields that control compensating deletes.

## API Design

A receipt mismatch can carry an owned `sandbox_id` on `CloudResponseContractError`. The example uses this ID to release an instance. A failed multi-size template operation can carry the creation-time default template ID. Each ID is used with its own resource.

## Alternatives considered

Restoring the per-size exception fields would reintroduce a retired public interface. Dropping the distinction between confirmed and uncertain creates or deletes could release the default template before the caller has identified the remaining sizes.

## Dependencies

The preview uses the POP template lookup when selecting a size. Without a requested size, a selector unknown to POP can still be submitted once to the instance service.

## Test strategy

Run the example with a simulated lost receipt, assert that it reports the default ID, and check that the original exception survives. Exercise a service selector with both synchronous and asynchronous clients, including a create rejection and a size request that must stop at the template lookup.

## Acceptance criteria

The example starts from the public SDK imports, retains the original failure, and only attempts cleanup for resources with known identities. Compensating deletes use confirmed create receipts and keep the default when another size could remain. The configuration guide explains the ownership lookup preceding each API key update, reset, or deletion.
