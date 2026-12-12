# Regional template build inputs

Status: implemented

## Problem

The public build dictionaries inherited December-only constraints on hosted August writes. A caller could not submit a Layer build action, an empty update copy, or a build step rejected by the December command validator. The adapter also erased explicitly empty action groups. [Issue 134](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/issues/134)

## Decision

Apply the hosted CreateTemplate and UpdateTemplate field shapes to build dictionaries. The service decides whether it can build a particular image, set of steps, or action combination.

## API Design

Both template kinds can submit the source fields, runtime configuration and the three actions. Layer creation preserves explicit generation or VPC bindings. Ordinary templates keep the SDK's second-generation default. The caller can omit the build configuration, provide source fields only, explicitly send an empty build object, or enable and disable individual actions. Creation action objects require the documented enabled flag. A source enterprise registry requires its instance ID on creation. When supplied, step types use the four documented instruction names and arguments are string arrays. Each step preserves omitted fields, empty arrays and input order. Update forwards empty action objects and rejects null for August fields with no null semantics.

## Alternatives considered

Applying the same validator to both service versions rejected regional requests before the caller could receive the write's diagnostics. The bound local template recipe can continue validating its own convenience methods independently of raw regional inputs.

## Dependencies

The regional POP catalog and signed control transport. The corresponding Go implementation is tracked in [Go issue 51](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-go-sdk/issues/51).

## Test Strategy

Capture signed sync and async traffic from Template.create and Template.update at a local HTTP transport. Compare source fields, all action flags, service errors and request IDs. Rebuild the installable wheel and run the complete SDK suite outside the checkout.

## Acceptance criteria

The outgoing method, path, body and action flags match the regional request. A source-only request keeps the action group absent. An explicitly empty group retains its position on the wire. Tests distinguish a local type or missing mandatory-field error from a regional service rejection.
