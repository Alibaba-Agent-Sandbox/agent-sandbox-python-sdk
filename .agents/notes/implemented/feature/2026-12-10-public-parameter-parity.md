# Parameter and result parity with the Go SDK

The regional client exposes the current Team gateway and the production POP API through seven resource bindings. Template and snapshot IDs and names are four independent create parameters. An explicit ID without a requested size can go directly to the service. Running instances accept additional named and inline volume mounts through a dedicated call with its own receipt.

Account-scoped operations can omit the Team. Numeric pagination preserves a missing page size. Quota input preserves an explicit null on each nullable concurrency field. Configured quota values use whole MB and reported usage can contain fractional MB. Template controls retain generation, image-copy and injection settings, prefix filtering and per-member write receipts.

A control result, page, or error exposes the request ID of the HTTP exchange that produced it. A nonempty body ID takes precedence, followed by the service request-ID headers. Client, connection and per-call options control request timeouts and support an explicit proxy and logger. A reconnect preserves the selected instance route and refreshes credentials from the new receipt. Bounded retries apply to a throttled connect with an eligible Retry-After.

Regenerate the public types with `python scripts/generate_control_sdk.py`. Run the installed-wheel tests and `python scripts/check_docs.py`. The matching Go module compares field locations, nested types, public call bindings and the data method signatures with this SDK.

An existing Layer template can receive an update through the ordinary template method. The service decides the outcome. An authorization rejection carries the ID of the attempted write. The direct physical-resource path accepts the same fields.

The Python 3.12 wheel job runs the matching Go revision’s control and data checks against this checkout and the installed wheel. The installed-wheel tests enumerate all public resource callables, distinguish template and sandbox helpers, and check each control’s request timeout and headers. When changing a shared contract, pin the reviewed counterpart commit in each workflow.

A per-page request inherits headers supplied when creating the paginator. A page override replaces only matching header names for that request and leaves the paginator defaults available to later requests. Regional examples select the POP endpoint for RAM operations and the Team gateway for Sandbox operations. An explicit Team gateway can be supplied with E2B_API_URL.

Catalog regeneration keeps the exact reviewed input. The regional CI check covers the product and version, all published API definitions, and every component reachable from their inputs, outputs or errors. Unreferenced component definitions can change independently.
