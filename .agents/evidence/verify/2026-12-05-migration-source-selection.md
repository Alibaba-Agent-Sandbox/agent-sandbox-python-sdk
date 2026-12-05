# Release-branch migration guide verification, 2026-12-05

Reviewed `docs/versions.md` against the public Python interfaces of preview `5057cc3`, the release branch at `15c5845` and the December candidate runtime at `9aca7a5`. All were built and installed separately using Python 3.12.15. The earlier release wheel from the review checkout had SHA-256 `71b37234d09e76d9c4a3bcbca9f81fae80dc0533cf744bbdf6b389bcd369e125`.

Ran the two signature checks from the guide on three installations without issuing a request. Printed together, the installed version, presence of `name` and presence of `max_results` yielded:

```text
0.0.1rc0 True True
0.0.1 False False
0.0.1 True True
```

The three lines are preview, earlier release and December candidate respectively. The earlier release exposes `ApiKey.delete(api_key_id, ...)`. Both aligned packages require the Team argument as well. Comparing sets of top-level business parameters across all nine resources yielded 19 differences between the earlier release and preview, and zero between the candidate and preview. Reviewed the source-specific Sandbox behavior, including the 204 update response, lazy Template list, connection result path and eligibility of earlier instances for pause/connect.

New signed sync and async first-page Team reads with the same Hangzhou RAM identity returned HTTP 200 and a list containing a `TeamInfo` on preview, and 400 `InvalidVersion` with the December candidate. This review made no cloud writes. The prior 40 positive preview control results, six preview refusals and runtime/location limits are recorded for the exact reproduced preview wheel. [Preview per-method evidence](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/5057cc3cc0b1b10b65152c7bb6480bc844afc094/.agents/evidence/verify/2026-12-05-preview-live-methods.md)

Three reviewers compared the cloud evidence, interface shapes and installation provenance, then cross-checked the two revised guides. The older branch still implements the August routes. December control acceptance and production streaming qualification remain open. [Target candidate](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/pull/19) · [Production tracking](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/issues/5)

All 46 rows of the nine resource tables are byte-identical to the detailed candidate comparison. Checked the local heading for the older build and the existing native POP anchor. The standalone documentation and relative-link check passed. Its optional comparisons with the historical research pack were skipped.

[Verified detailed December comparison](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/a03ad0f67f86e0216bbfc5306b9ccbccbb7aec0a/docs/versions.md) · [Installed packages and signed calls](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/a03ad0f67f86e0216bbfc5306b9ccbccbb7aec0a/.agents/evidence/verify/2026-12-05-preview-migration-retest.md)
