# Preview template sizes and Sandbox selection

Tested on 2026-12-09. The wheel is `agent_sandbox_python_sdk-0.0.1rc0-py3-none-any.whl`, SHA-256 `2e21a3ae0baebcc92c5e760389de478977a5e11031bc0c039c0b3ca839cd2156`. The feature starts from preview source `244e24c`. Template and Sandbox IDs below are redacted consistently per run.

## Installed package

The locked package was installed outside the SDK checkout and imported with `python -I`. The full suite gave 524 passes on Python 3.10.20 and 524 passes on Python 3.12.15. Two hosted scenarios are opt-in in each local run. Seven new discriminating cases failed against the preceding additive/partial-selection implementation. Fixed Tea dependencies emitted deprecation warnings on 3.12.

Both public clients rejected CPU-only and memory-only inputs before any template lookup or instance write, for ID and name selectors. The controlled service recorded one instance request with the matched size's ID, even when the supplied ID was another size. A rejected template lookup preserved the service error and made zero instance requests. The same tests exercised absent/empty overrides, `[]`, repeated sizes, invalid JSON, and changing the environment after creating a template. The example selected an actually returned size in the built-in, default-only and custom cases.

## Hosted service

Ran `tests/live/test_template_profiles_service.py` against the Hangzhou service with an existing Team key and scoped RAM access. The first run exercised both modes with a repeated default. A separate sync run used the guide's exact configuration. The variable was cleared after template creation in every run.

| Client | Default and configured array | Returned sizes in order | Instance read after connecting | Command output and exit | Owned templates confirmed deleted by original ID |
| --- | --- | --- | --- | --- | --- |
| Sync, user-guide example | 1/2048, `[{"cpu":4,"memory_size":12288}]` | `[(1, 2048), (4, 12288)]` | `(4, 12288)` | `("ready", 0)` | 2/2 returned 404 |
| Sync, repeated default | 2/4096, `[{"cpu":4,"memory_size":12288},{"cpu":2,"memory_size":4096}]` | `[(2, 4096), (4, 12288)]` | `(4, 12288)` | `("ready", 0)` | 2/2 returned 404 |
| Async, repeated default | Same as the preceding row | `[(2, 4096), (4, 12288)]` | `(4, 12288)` | `("ready", 0)` | 2/2 returned 404 |

For each run `Template.create` returned two distinct IDs, `<T1>` (default) and `<T2>`. Both were independently observed as ready through `Template.get_info`. The filtered template list had one logical entry. `Sandbox.create(template_id="<T1>", cpu=4, memory_size=12288, …)` returned `<S1>` and the visible default template ID `<T1>`. Instance details after connecting reported 4 vCPUs and 12288 MB. The instance list found that instance. Both templates reflected the requested update. The test killed its instance, checked its 404, deleted its templates and checked both original IDs and the filtered list. No manual deletion was necessary.

## Review

Independent reviews checked the source of both SDK-written cloud tags, configuration boundaries, exact template ID selection, permission failures and the seven flowcharts. Python and Go control parity covered 37 methods, 74 sync/async signatures, 170 fields and 79 nested or request/response types. Documentation and generation checks ran locally. The current business scenarios used a fixed region and package. This run does not certify unrelated cloud controls or publish the wheel.
