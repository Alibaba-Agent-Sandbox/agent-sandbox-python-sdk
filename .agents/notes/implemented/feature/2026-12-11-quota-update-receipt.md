# Quota updates and the usage receipt

`UpdateTeamQuota` on the 2026-12-15 API returns `TeamQuotaEnvelope`. Its required `usage` object exposes the current usage alongside the updated quota. Both synchronous and asynchronous clients apply the response schema supplied with this SDK and return a `QuotaUsageInfo` object. If a success response omits `usage` or sends `null`, the client raises `CloudResponseContractError` with the response status, request ID and field path. Explicit zero usage values are valid.

Maintain the rule in the contract source and generator used by this version. The preview client handles the deployed regional response separately. The signed HTTP regression in `tests/test_resource_routes.py` exercises all three shapes through the public resource.
