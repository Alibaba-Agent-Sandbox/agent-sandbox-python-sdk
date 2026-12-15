# Nullable gateway fields and empty identity options

Status: implemented

## Decision

The newly projected gateway `templateName` and `resourceTags` fields must not
invalidate a successful receipt when the service supplies null. Allow null in
the Sandbox and connection response fields and in the shared output tag key and
value. Preserve null as `None` and omission as `UNSET`; leave request types and
schemas unchanged. This uses the existing output model mechanism.

Translate OAuth options into a temporary network mapping and only add it when
there is encoded content. Preserve an explicitly supplied empty network object.
An omitted build name remains omitted in the request and displays as an empty
name in progress messages.

When a custom-domain response supplies a cursor, the next request removes the
preceding numeric page and page size. The caller's initial request stays intact.
The existing cursor-to-numeric continuation remains based on the returned page.

## Verification boundary

Public synchronous and asynchronous HTTP regressions reproduce the rejected
null receipts, unintended network object and `None` log text before the change.
They cover create, connect, detail and list, null tag members, omitted versus
explicit empty network, service errors and request IDs. Repository checks and
test-run logs are recorded outside the checkout. No new cloud capability or
general credential-filtering policy is implied.

`test_domain_pagination.py` checks cursor-to-numeric continuation, the return to
cursor paging, and a repeated numeric successor with the current request ID in
both synchronous and asynchronous public calls.
