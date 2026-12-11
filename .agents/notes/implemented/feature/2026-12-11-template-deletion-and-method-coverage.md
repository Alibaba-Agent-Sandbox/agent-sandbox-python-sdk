# Template deletion and public method acceptance

Status: implemented

## Problem

The regional Template deletion response can carry business status fields alongside its acknowledgement. Its status fields must remain readable even though the public acknowledgement model only declares code, message and request ID. Method acceptance must exercise the HTTP route a user can actually reach, including the Team-key routes exposed by the preview.

## Decision

Recognize explicit business failures in regional POP envelopes. Use the validated native deletion response for `Template.delete`, preserving its status fields and the public acknowledgement. Exercise the control methods, bound instances, and E2B data operations through the installed SDK. Store run-specific observations outside the checkout.

## API design

`Template.delete` retains `code`, `message` and `request_id`. Its `extra_fields` holds `success` and `httpStatusCode` when returned. `api_metadata.status_code` holds the actual HTTP status. Multi-size deletion returns the default size's acknowledgement and its per-size write metadata. An explicit false business status or embedded 4xx/5xx raises `CloudApiError` carrying the service request ID.

## Alternatives considered

Extending every acknowledgement with template-only fields would change other public results. The existing extra-fields mapping also lets callers distinguish a missing status from an explicitly returned value.

## Dependencies

The regional POP service supplies template results. The Team-key HTTP service supplies preview instance operations. E2B supplies command, PTY and filesystem methods.

## Test strategy

Use independent HTTP request and response fixtures for each public control method and its error. Check the optional fields on single and multi-size deletion. Match resources by returned ID, Team, unique name and tags for cleanup. On pending multi-size reads, verify that every observed and missing member belongs to the create receipt before polling again.

For snapshot recovery, restore by UUID and by qualified name on separate instances. Compare the source file bytes in each restored instance and independently check deletion. For optional private ports and named mounts, compare bytes against the supplied fixtures.

## Acceptance criteria

Callers can read a successful template deletion response and each size's write metadata. A business error retains its request ID. All public control routes are exercised through the installed package, and the optional cloud scenarios distinguish unobserved state, service rejection and verified business effects.
