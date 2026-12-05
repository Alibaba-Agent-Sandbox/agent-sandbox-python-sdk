# Canonical Python fields and regional migration check

On 2026-12-05 the candidate and the aligned preview were built and installed in separate Python 3.12.13 environments outside their respective source trees. The supplied original `openapi (3).json` had SHA-256 `975a5c6fc57a4cb2681defcb11b06ea3768c1d6189b1ac3184aa0f51dd9cd170`. The target wheel SHA-256 was `caef4cbc8ec63cd661ad7a230e2d24f2cd459458c22a7b9a84600084830f902c`. The preview wheel SHA-256 was `917c2bffadbe7492ea1c8be2b9dca0c309d56917ff8a5144e1764f8e8e785713`.

| Verification | Observed result |
| --- | --- |
| Original OpenAPI to release projection, then `python scripts/generate_control_sdk.py --check` | 57 operations in the projection. Six operations carry a disabled SDK exposure flag, five custom-domain operations are assigned to the native API, and 46 are exposed in 18 synchronous/asynchronous resource classes. |
| Compare installed `inspect.signature()` strings for the same bound actions on both wheels | All 92 signatures matched, including parameter order, kinds, defaults and return annotations. There are 66 path, 40 query and 88 JSON business-parameter occurrences. Thirteen methods take `template_id`. The SDK call options are counted separately. |
| Compare every declared `TypedDict` and dataclass in the installed `_models` modules | All 49 declared input structures (154 fields) matched, including annotations. All 68 result structures (391 fields) matched in names and order. On 101 fields the preview annotation also permits `UnsetType`. There were no other output type changes. |
| Migration guide cross-check | Each of its 46 rows was compared with the method arguments, requiredness, HTTP method and path from the contract. All nine resources were present. |
| `SDK_TEST_OPENAPI=<supplied original> <installed-python> -I -m pytest -q <target checkout>/tests` | 259 passed on Python 3.10 and 259 passed on Python 3.12. Tests include sync/async rejection of a misspelled nested field and preservation of case in application maps. |

## Signed read on the managed service

The two installed wheels used the same RAM identity and Hangzhou regional endpoint. For the sync and async `Team.list(max_results=1)` calls, the script requested the first page and printed package version, mode, HTTP status and either the page type and size or the service error code. The actual output was:

```text
0.0.1 sync 400 InvalidVersion
0.0.1 async 400 InvalidVersion
0.0.1rc0 sync 200 TeamPage 1
0.0.1rc0 async 200 TeamPage 1
```

The target contract, code and installed package were checked locally. Successful target control execution still needs a managed service accepting this API version. The preview's successful cloud calls use its own private transport. [Detailed migration guide](../../../docs/versions.md)
