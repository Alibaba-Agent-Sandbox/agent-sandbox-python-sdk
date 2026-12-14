# Preview upload paths, control values and onboarding

Status: implemented

## Problem

Multipart filenames can map two distinct paths to one name. Empty cursors were lost on selected list routes. An empty template ID in an ordinary creation receipt prevented access to an otherwise usable sandbox. An acceptance fixture relied on a removed key cache.

## Decision

Keep the bound E2B filesystem and signatures. For a multipart batch with a quote or control character, submit each file using the native single-path request. Preserve the original ordering, stop on failure and leave completed writes visible. Forward explicit empty list tokens and retain terminal empty response tokens. Check the identity of managed templates even when the response ID is empty.

## API design

No new public option. The exceptional multipart batch can make multiple requests. A terminal empty token does not cause a further page fetch. A missing value remains distinct from an empty string. The fixture observes the actual creation receipt on its own client for cleanup. It never tries to identify a new key from its position in a list.

## Alternatives considered

Escaping the MIME name again loses literal percent names. A global patch would affect unrelated E2B users. Keeping credentials in the SDK for a test would introduce stale reads after rotation.

## Dependencies

The current POP and Team routes and E2B 2.51.0 remain in use. The walkthrough separates Team Key access from RAM template management and explains endpoint selection.

## Test strategy

Check the posted path, returned path and bytes for special and literal percent names on both Python interfaces. Exercise explicit empty inputs and sparse receipts on local HTTP. Test receipt capture and failure cleanup in the key fixture. Execute both complete tutorial examples against a disposable instance.

## Acceptance criteria

Distinct filenames coexist, values reach the intended route, empty last pages end iteration and a managed template mismatch stays observable. Examples show the request IDs and clean up only their own resources.
