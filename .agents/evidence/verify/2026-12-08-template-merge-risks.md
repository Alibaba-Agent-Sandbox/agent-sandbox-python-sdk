# Cloud-authoritative multi-size template selection

Reviewed the [proposal](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/6114f48258e0e95193248e7a1810cc8eeb03b19c/design/多规格模板与批量操作设计.md) at draft base `6def5628b190371ef5b9cde448571661d491198f` in [PR 77](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/pull/77). The [preview parameter guide change](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/pull/78) documents the current single-template calls.

## Contract and examples

- Verified the source SHA-256 `975a5c6fc57a4cb2681defcb11b06ea3768c1d6189b1ac3184aa0f51dd9cd170` and compared the original contract with the checked-in projection. Template runtime CPU is a positive whole number. Memory is a positive int32 in MB. The existing CreateSandbox request contains the template and snapshot selectors and no CPU or memory setting. Its lifecycle fields apply to one instance.
- Checked the original UpdateTemplate description for recursive object patches, replacement of arrays, omission and explicit null. Checked the 404 descriptions for GetTemplate and DeleteTemplate, native build state values and the pending physical idempotency guarantee. The preview adapter rejects a template update containing null and a token on single-template creation.
- Compiled all five design Python examples with top-level await enabled. Parsed the actual JSON example and physical name table. An independent ordered-set calculation gave 4, 3, 5 and 4 unique sizes for: a 1/2048 default, a 2/4096 default, a 1/2048 default plus the example file, and a 4/8192 default plus that file. Permuting or repeating the two file entries preserved membership and the default. CPU 4 alone matched two sizes, memory 2048 matched one, and CPU 3 matched none. Matched all four illustrated cloud names and checked the 36/37 character length boundary against the [console rules](https://help.aliyun.com/zh/agent-sandbox/console-management-custom-templates).

## Failure cases and review

Re-ran the existing local experiment with `python .agents/evidence/verify/2026-12-08-template-recovery-model.py`. It recovered four original IDs after an interrupted create. During an interrupted delete it returned the following per-member values.

```text
[('T1', 'pending'), ('T2', 'done'), ('T4', 'failed'), ('T8', 'pending')]
```

After deletion and reuse of the public name, the retired IDs did not resolve to the new template. The concurrent creation experiment produced one reservation and one conflict. This model uses SQLite for a simulated coordinator and resource service. It assumes the resource operation and its receipt can be committed together. The SDK does not implement or ship that coordinator.

Independent review covered spec merging, scoped membership and paging, failure recovery, and the public preview inputs. The second pass checked the document against counterexamples including a console user claiming the third name after preflight, a deleted member replaced by a different ID, missing vs. explicitly empty size input on retry, reading a deleted member after losing permissions, and an unavailable membership service during launch. The design stops conflicting writes when ownership or the outcome is unknown. These latter cases remain acceptance scenarios for a cloud implementation.

## Repository checks

`python scripts/project_control_contract.py '/path/to/openapi (3).json' --check` and `python scripts/generate_control_sdk.py --check` passed (46 control operations, 18 sync/async classes). `python scripts/check_docs.py` and `git diff --check` passed. The standalone worktree has no optional historical design research pack. No SDK code, migration guide or package version changed. No cloud resources were created and no multi-size cloud success is claimed.
