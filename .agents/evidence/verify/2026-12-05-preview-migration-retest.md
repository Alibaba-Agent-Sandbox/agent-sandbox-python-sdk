# December migration guide verification, 2026-12-05

The documentation change covers `docs/versions.md`, `docs/README.md` and `docs/data.md`. No runtime files changed. The candidate uses the supplied December OpenAPI with SHA-256 `975a5c6fc57a4cb2681defcb11b06ea3768c1d6189b1ac3184aa0f51dd9cd170`.

## Installed packages and interfaces

Built wheels with `uv build --wheel` from preview `5057cc3`, candidate `9aca7a5` and the earlier release branch `15c5845`. Installed them in separate locked CPython 3.12.15 environments outside the source trees. The rebuilt preview wheel matched the prior live-tested SHA-256 `07249dd985b4c722b84245f0f4c3b7bb8a78d28fb0a31cbf7e9ead811062999e`. The candidate wheel matched `28d31f0972c2a7fed42b077e47d45e6504fbe004fc5caa117c659ff76e198d78`. The candidate installation command printed in the comparison was also executed in a fresh environment. Pip recorded commit `9aca7a5edf1a69c2f0e54d764f7ce95c61268078` in its installed VCS provenance.

- All 46 bound sync and 46 bound async signatures on the preview and candidate wheels matched, including parameter order, defaults and return annotations. Compared the method table with those signatures and its wire locations, requiredness, verbs and paths with the December projection. There are 194 top-level business parameter occurrences. The nine resources and 46 table rows each matched their expected operation.
- All 49 declared input structures and 154 fields matched. Across 68 result structures, all 391 field names and positions matched. The preview also permits `UNSET` on 101 fields. The earlier release branch and this preview have 19 methods with different top-level sets of business parameter names. The version check printed `True, True` on the aligned preview and candidate, and `False, False` on the older release. A fourth independent installation of preview wheel `c48647d48f6e…` also printed `False, False`. The ignored local preview distribution previously held that older wheel. It was retained by checksum in its local archive and the verified `07249dd985b4…` wheel was restored to the preview output path.
- Ran the installed-wheel pytest suites on CPython 3.12.15 with the supplied original selected by `SDK_TEST_OPENAPI`. Preview passed 430 tests and the candidate passed 259. These are local regressions.

## New signed calls

On Hangzhou POP, used the same RAM identity in the two isolated environments. Called `Team.list(max_results=1)` followed by `next_items()`, and `AsyncTeam.list(max_results=1)` followed by `await next_items()`. Below is the output for version, mode, HTTP status and the selected Python types, page length and presence of a returned Team ID. For an error, the output comprises version, mode, exception type, status and service code.

```text
["0.0.1rc0", "sync", 200, "CloudPaginator", "list", 1, "TeamInfo", true]
["0.0.1rc0", "async", 200, "AsyncCloudPaginator", "list", 1, "TeamInfo", true]
["0.0.1", "sync", "CloudApiError", 400, "InvalidVersion"]
["0.0.1", "async", "CloudApiError", 400, "InvalidVersion"]
```

An initial harness attempt loaded credentials after importing the credentials SDK and failed before the product request. The rows above were recorded in new processes with credentials set before SDK import. The four reads created no resources.

## What the reviewed cloud record supports

Read the prior raw control and runtime transcripts tied to the exact preview wheel. In each mode 40 controls received successful service responses. Six raised before I/O, including the first fetch of the Template paginator. Replayed those twelve refusal paths from the installed package, matching the recorded exceptions with no TCP connections. There are 25 instance data methods and 21 helpers, with 92 public reference sections in total. Regional envd 0.6.1 ran 25/25 data cases in both modes. On 0.5.2 both ran 24/25, differing on the second mkdir. On a workstation using 0.6.1 both shared-client runs had 4/25 successful scenarios. With a fresh process for each case the scores were 15/25 sync and 14/25 async. Cases can fail during setup. The active-stream cause is unresolved. Some optional inputs need higher envd versions. The latest final wheel covered explicit Team Key lifecycle, while automatic first issuance/reuse also has an earlier independent cloud run. [Preview transcripts and method evidence](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/5057cc3cc0b1b10b65152c7bb6480bc844afc094/.agents/evidence/verify/2026-12-05-preview-live-methods.md) · [Workstation stream tracking](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/issues/30)

The latest 45 retained successful cloud pool reads had `currentError=null` and actual observations for the other four nullable fields. The four other explicit-null variants were exercised on the installed preview in response tests. Counts of zero, explicit null and omitted fields retain distinct meanings. For protected signed file URLs, separate live transfers checked HTTP status and exact bytes. The December envd scenarios used a current-service instance and an explicitly bound target-shaped response. December POP create/connect and the resulting application path still need a managed endpoint that serves that API version. [Target data evidence](2026-12-04-target-control.md) · [Production acceptance](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/issues/5)

## Cross-review

The first round checked raw preview method results, the December contract and installed-source selection independently. The second round challenged each comparison against the other artifacts, including lazy pagination, missing versus null, status versus Python list, PUT/PATCH network groups, and the scope of data-plane and cloud success. The guide links readers to the exact public methods and their observed results.

The supplied-original projection, control generation and generated control reference passed their `--check` options. The standalone documentation check passed with the optional historical design pack absent.
