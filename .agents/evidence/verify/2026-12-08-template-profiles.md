# Preview multi-size template verification

The change was tested against the hosted Hangzhou preview service using independent Python and Go processes. The applications shared a transactional cloud record through a small SQLite service in one disposable, protected Sandbox. The physical templates, instance creation and commands used the real Alibaba Cloud service. The TableStore adapter has separate coverage.

## User-visible observations

- A Python create with 1 core and 2048 MB returned the real default ID. Independent native reads found four distinct template IDs and eventually four `ready` builds. Initially three of those builds were still `building` after all four creation receipts had succeeded.
- A Go create with 2 cores and 4096 MB created three physical templates. Replaying each creation from the opposite SDK with the same token returned the same default ID. The filtered SDK list displayed one public template.
- Go requested 4 cores and 8192 MB. The native instance detail returned those values, `printf go-profile-ready` returned `go-profile-ready` with exit code 0, and Python connected to the same sandbox ID. Python started an instance using a non-default member ID and omitted both sizes. The independent instance detail showed the original default of 1 core and 2048 MB. Go reconnected to that same sandbox. Both SDKs returned the default template ID.
- Shared configuration changes were visible in each physical template. A controlled interruption was introduced before a later physical deletion. One member had already been deleted by the real service. A new Python client could inspect progress from that deleted member's ID. The Go client continued by the delete operation ID. Failure injection and real service side effects are separate observations.

## Build and regression checks

The package was built as an sdist and a wheel. The wheel was installed in fresh, locked CPython 3.10.20 and 3.12.15 environments with the Tablestore extra, and pytest ran with `-I` from outside the checkout. The package's generated control declarations and Markdown links were checked with `scripts/check_docs.py` and `scripts/generate_control_sdk.py --check`.

## Repeating the check

For the built-in TableStore adapter, use an existing dedicated table with the string key `scope` and unlimited TTL, a test Team, a working image and the corresponding Sandbox and TableStore permissions. Set `SANDBOX_ENDPOINT`, `SANDBOX_TEAM_ID`, `SDK_ACCEPTANCE_TEMPLATE_IMAGE`, `OTS_ENDPOINT`, `OTS_INSTANCE` and `OTS_TABLE`. Use a configured RAM identity. `SANDBOX_API_KEY` is optional when RAM can read the Team's one available key. `SDK_LIVE_TEMPLATE_PROFILES=1 python -m pytest -q tests/live/test_template_profiles_service.py` operates on a fresh template and instance. It checks the physical resources separately during cleanup. No TableStore instance was available to the verification identity in Hangzhou. The dedicated live TableStore test is therefore an explicit skip. The optional adapter was exercised with the official Python SDK request and response types. [TableStore RAM actions](https://www.alibabacloud.com/help/en/tablestore/authorization-policy-syntax-and-elements)

## Adversarial review

The first review compared native OpenAPI fields, availability of a durable operation ID, restart behavior, and the boundary between request rejection and build failure. The second compared Python and Go call paths, cloud-name collisions, reconnection to previously created instances, immutable origins, partial deletion, lost receipts, stale operation handles, Team access, canonical endpoint and CPU encoding. The regression suites exercise rejected operations and deliberately lost responses. The hosted run supplies positive infrastructure results. No real service outage or crash of the managed control plane was induced.
