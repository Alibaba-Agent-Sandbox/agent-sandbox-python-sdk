# Parameter and result parity with the Go SDK

The regional POP client continues to sign and send the supplied versioned contract. The public control set contains 37 operations on seven resources. Template listing supports a case-sensitive name prefix across cursors. Response extensions describe only data supplied by a successful response and are separate from write inputs.

A control result, page, or error exposes the request ID of the HTTP exchange that produced it. A nonempty body ID takes precedence, followed by the service request-ID headers. Client, connection and per-call options control request timeouts and support an explicit proxy and logger. A reconnect preserves the selected instance route and refreshes credentials from the new receipt. Bounded retries apply to a throttled connect with an eligible Retry-After.

Regenerate the public types with `python scripts/generate_control_sdk.py`. Run the installed-wheel tests and `python scripts/check_docs.py`. The matching Go module compares field locations, nested types, public call bindings and the data method signatures with this SDK.

Snapshot list results apply the response-only field projection when resolving the page request ID. A missing or blank body ID and a valid service header produce the same ID in the typed page and its metadata. The public routing fixture exercises both sync and async pages.

The version comparison records that an attempted Layer update returns the service disposition and its request ID through the ordinary Template update call.

The Python 3.12 wheel job runs the matching Go revision’s control and data checks against this checkout and the installed wheel. The installed-wheel tests enumerate all public resource callables, distinguish template and sandbox helpers, and check each control’s request timeout and headers. When changing a shared contract, pin the reviewed counterpart commit in each workflow.

A per-page request inherits headers supplied when creating the paginator. A page override replaces only matching header names for that request and leaves the paginator defaults available to later requests.
