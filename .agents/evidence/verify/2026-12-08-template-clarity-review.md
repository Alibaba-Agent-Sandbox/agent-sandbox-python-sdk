# Template sizing and operation recovery review

Reviewed preview `main@fd7aaea`, the [method reference](../../../docs/preview-methods.md#template) and the [multi-size proposal](../../design/多规格模板与批量操作设计.md). The only service calls in this review were reads in Hangzhou.

## Independent review

Three reviewers first examined the preview's Python/POP types, the template user's flow, and partial cloud writes. On the revised text they cross-checked the method inventory, list results, loss of the create response, deletion by a previously removed ID, and the draft's reliance on cloud support. The following counterexamples drove changes.

| Case | Result |
| --- | --- |
| CPU is `2` in one response and `2.0` in another | Both Template list and detail preserve the Python value type. The method tables and input dictionary descriptions accept whole-core CPU values. |
| A delete response has `{}` and a request ID only in its header | `dict(result)` is empty and `result.request_id` is readable. A zero-byte 200 is a different response and fails the template decoder. |
| All template IDs exist but one build failed | In the proposal the template is visible. A new launch fails with its current status. A rejected physical create leaves an incomplete operation with different recovery actions. |
| A client has its original token and no operation ID | The proposed read accepts either identifier. Retrying an uncertain write still requires confirmation of its outcome or a valid service deduplication guarantee. |
| A physical member was deleted or its name was reused | Only the original recorded IDs belong to that delete. Console visibility, the merged SDK entry and completion of individual writes have separate meanings. |

## Source and installed package checks

- `uv sync --locked --group dev` and `uv build --wheel` succeeded on Python 3.12.15. Installed the wheel with `uv pip install --no-deps --reinstall`. SHA-256 was `416b74d8977d56d8bb549ef23c7b67cc5b6307aa4a90158a9f8cbbb5494f0774`. From outside the checkout, `python -I -m pytest -q --disable-warnings <checkout>/tests` passed all 490 tests (201 warnings).
- All 46 installed control method pairs have matching sync/async parameter names. The proposal's inventory contains all 14 methods accepting a template identifier or name plus the four additional methods that can return one. `WarmPool.list` takes a Team and pagination parameters. The preview's `Sandbox.create` does not accept CPU or memory keywords.
- Exercised request preparation for independent and combined CPU and memory values, integer and float CPU inputs, positive int32 memory limits, and invalid types on normal templates. Layer creation accepted omission and `None` for the runtime configuration, and refused a supplied dictionary. Verified the alias and UUID paths, list/detail CPU values and delete response decoding against the installed package.
- Compared the documented RAM actions, status names and CPU rules with the August metadata, preview source and supplied December OpenAPI. The August metadata describes `error` as build failure. The December contract can also use it for a failed delete. `python scripts/project_control_contract.py '<supplied OpenAPI>' --check` and `python scripts/generate_control_sdk.py --check` passed.
- All 203 fenced code/output blocks in the user guide matched the base byte for byte. The 103 Python examples in the guide and the four proposed examples compiled. Checked the placement and optionality of the size fields, the three-/four-size examples and the four per-member outcomes in the partial-delete example.
- `python scripts/check_docs.py` passed for 105 Markdown files and 484 local links/anchors. The standalone checkout skips optional regeneration from the historical research pack. `git diff --check` passed.
- Re-ran the [existing SQLite experiment](2026-12-08-template-recovery-model.py) with `python -I`. It recovered the original four IDs after a lost create response, reported an interrupted deletion, kept a same-name replacement separate, and reserved a concurrent name only once. Its simulated provider stores a write and its receipt together. Multi-size creation, guarantees of retry and deletion, and performance still require a cloud implementation and live acceptance.

## Template list example

The [earlier cloud capture](2026-12-07-gen2-preview-methods.json) contains successful sync and async ordinary-template CRUD and a **tag-filtered**, one-item sample. The initial sample check incorrectly compared that page with the guide's unfiltered list. For the exact example, selected one visible Team with `client.Team.list(max_results=1)`, then ran the installed wheel's `client.Template.list(team_id=team_id, max_results=2).next_items()` and the equivalent async call. The first attempt did not resolve RAM credentials. Loading the existing environment credentials before importing the credential provider allowed the calls to proceed.

Both template queries returned HTTP 200 and the same ordered IDs. The following is the printed result for each call, with only the two IDs and names replaced. It matches the existing guide.

```text
[{'template_id': '<template-id-1>', 'name': '<template-name-1>', 'template_type': 'default'}, {'template_id': '<template-id-2>', 'name': '<template-name-2>', 'template_type': 'default'}]
```

No cloud resources were created or changed. Earlier create, update and delete outcomes remain scoped to their original service runs.
