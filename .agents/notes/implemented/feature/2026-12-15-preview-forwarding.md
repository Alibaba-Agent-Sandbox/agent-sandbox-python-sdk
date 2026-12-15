# Preserve gateway fields and caller omission

Status: implemented

## Decision

Keep service-returned `templateName` and `resourceTags` in Sandbox create, connect,
detail and list results. Retain additional gateway fields while keeping known
credential fields and raw authentication/network containers in their existing
explicit paths. This is field preservation, not a general secret scanner.

Move `allow_internet_access` to its gateway field without synthesizing an empty
`network` object. Preserve an explicitly empty network object. Remove the preview
`oauth.user_federation` declaration and its local reference scan: the actual
provider reference belongs in the network rule; the remaining OAuth identity
options continue to use the gateway's existing encoding.

Omit the template build name when both `name` and `alias` are omitted. Preserve
explicit empty names and the existing alias precedence. Treat a null list cursor
as absent. When a custom-domain response supplies numeric continuation fields,
send its next page and page size without retaining the preceding cursor or
`max_results` query.

A malformed SDK profile marker does not prevent reading the physical template
by ID or forwarding an unchanged instance template name without size selection.
It does not establish group membership. Confirmed-group discovery, missing-member
failures, explicit size selection and group writes keep their existing behavior.

## Validation

Regression tests use the public synchronous and asynchronous methods against
controlled HTTP responses. They inspect request bodies and query strings,
returned fields, omission versus empty values, service errors and request IDs.
The profile tests pair listing with detail reading, pass exact physical and
logical names unchanged, and verify that an unconfirmed group is not mutated.
Generator, documentation and full test outcomes belong in the change review;
test logs remain outside the checkout. These local checks do not establish
additional cloud-service capabilities.
