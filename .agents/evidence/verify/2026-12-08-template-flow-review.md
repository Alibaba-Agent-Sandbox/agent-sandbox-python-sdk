# Multi-size templates from creation to cleanup

Reviewed the [design](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/893254c16a77b9d176158f2629d4ad14749e4dc6/design/多规格模板与批量操作设计.md) in [draft PR 77](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/pull/77). The starting revision was `3c17967207d4ff3bfa1fc8d1ea88d11d2e5089e9`. The current preview supplies the baseline for parameters and return values. The proposed multi-size operations require service support.

## Two rounds of review

| Area | First-round counterexample | Second-round disposition |
| --- | --- | --- |
| User-visible IDs | Opening the 4/8192 size of a template whose default is 1/2048 makes a default template ID insufficient for addressing the 4/8192 warm pool. | All directly launched members return the same public template ID. The sandbox ID addresses the individual instance. Template details pair every accessible member ID with both CPU and memory. Warm pool calls use that physical ID. Source lookup failure after a successful ordinary instance read preserves its original fields. |
| Source, scope and paging | Reusing a name after deletion, restoring a snapshot, or matching a legacy alias can assign a running instance to the wrong template. | Use authorized, scoped original identities for as long as the instance record is visible. A template filter only selects direct launches in the original batch and preserves other query filters. Recovering a snapshot creates a new instance with a different source. Optional source lookup and required filtering have different failure behavior. |
| Launch and recovery | Retrying an unknown launch even on the same physical template can create two instances. A lost source registration can hide an already accepted launch. | Require a conclusive original receipt or a still-valid replay guarantee allowing the identical request. Preserve an already confirmed sandbox ID for lookup and cleanup. The current preview provides no launch-token deduplication. |
| Template mutations | Cancellation can race with the final receipt. Applying a correction to independently updated members can leave two different images even when both builds appear ready. | Publication and cancellation compete for one cloud transition. Retain late IDs for cleanup if cancellation won. A corrective update uses the previous common target configuration after outstanding writes have settled or have been fenced at the resource. A missing update receipt cannot justify reapplying an old patch over a later edit. An explicit delete targets only the recorded member IDs. |
| Existing preview | A name lookup may yield an ambiguous physical UUID. An instance may omit its actual memory allocation. A single-template region cannot fulfill an ordinary new multi-size create. | Check the gateway can select the verified ID before launching, retain missing measurements, and return unsupported before the first template write in that region. Existing verified single templates retain their original path. |

All 46 synchronous control methods and their async signatures were inspected. The review reproduced the [method inventory](2026-12-08-preview-template-identifiers.md): 13 with a top-level `template_id`, plus `Template.create(name=...)`; four additional methods return a template identity. The 18 methods cover five Template operations, four Sandbox operations, five WarmPool operations and four TemplateCache operations. Three Template writes affect multiple physical templates. A successful preview `Sandbox.update` has an empty receipt. Layer IDs and snapshot names identify separate resources.

Checked `Sandbox` and `SandboxConnection` in the supplied OpenAPI. CPU and memorySize describe actual allocations and may be absent. The preview adapter converts the older MiB fields into whole decimal MB only when exact. `CreateSandbox` does not take CPU or memory; the proposed SDK selectors resolve to one physical ID. The preview selector rejects an ambiguous UUID even if obtained through the name lookup. The supplied contract documents the unknown idempotency outcome explicitly. No candidate success receipt was substituted for a current service result.

## Reproducing two gaps in the earlier local model

From the repository root, run the following Python with the standard library. It uses the original experiment's publication query, then checks both possible orderings for a guarded transition. SQLite models local behavior only.

```python
import runpy
import sqlite3

previous = runpy.run_path(".agents/evidence/verify/2026-12-08-template-recovery-model.py")
db = sqlite3.connect(":memory:")
db.executescript("""
    CREATE TABLE templates (generation INTEGER PRIMARY KEY, phase TEXT, published INTEGER);
    CREATE TABLE members (generation INTEGER, cpu INTEGER, id TEXT, step TEXT,
                          PRIMARY KEY (generation, cpu));
    INSERT INTO templates VALUES (1, 'cancelling', 0);
    INSERT INTO members VALUES (1, 4, 'T4', 'done');
""")
assert previous["publish"](db) == 1
print("earlier publication:", db.execute("SELECT phase, published FROM templates").fetchone())
try:
    db.execute("INSERT INTO members VALUES (1, 4, 'T4-more-memory', 'done')")
except sqlite3.IntegrityError:
    print("earlier member key: rejected second 4-core size")
else:
    raise AssertionError("expected the earlier CPU-only key to collide")

db.executescript("""
    DROP TABLE members;
    CREATE TABLE members (generation INTEGER, cpu INTEGER, memory_size INTEGER, id TEXT, step TEXT,
                          PRIMARY KEY (generation, cpu, memory_size));
    INSERT INTO members VALUES (1, 4, 8192, 'A', 'done'), (1, 4, 12288, 'B', 'done');
""")
assert db.execute("SELECT count(*) FROM members").fetchone() == (2,)
publish = """UPDATE templates SET phase='published', published=1
             WHERE generation=1 AND phase='creating' AND published=0 AND NOT EXISTS
             (SELECT 1 FROM members WHERE generation=1 AND (id IS NULL OR step!='done'))"""
cancel = """UPDATE templates SET phase='cancelling'
            WHERE generation=1 AND phase='creating' AND published=0"""
for first, second, expected in [(cancel, publish, ("cancelling", 0)),
                                (publish, cancel, ("published", 1))]:
    db.execute("UPDATE templates SET phase='creating', published=0 WHERE generation=1")
    assert db.execute(first).rowcount == 1
    assert db.execute(second).rowcount == 0
    observed = db.execute("SELECT phase, published FROM templates").fetchone()
    assert observed == expected
    print("guarded transition:", observed)
db.close()
```

Observed output:

```text
earlier publication: ('cancelling', 1)
earlier member key: rejected second 4-core size
guarded transition: ('cancelling', 0)
guarded transition: ('published', 1)
```

The [earlier experiment](2026-12-08-template-recovery-model.py) still reproduces its original interrupted creates, partial deletion and name reservation. The interleavings above exercise a different invariant. Neither experiment establishes atomicity across cloud services, hardware allocation or support for a new service endpoint.

## Verification

- The supplied OpenAPI SHA-256 was `975a5c6fc57a4cb2681defcb11b06ea3768c1d6189b1ac3184aa0f51dd9cd170`. `python scripts/project_control_contract.py '/path/to/openapi (3).json' --check` and `python scripts/generate_control_sdk.py --check` matched the checked-in 46 operations and 18 sync/async resource classes.
- Built the unchanged preview wheel using locked project dependencies, reinstalled it without source dependencies, and imported it from site-packages outside the repository. Python 3.12.15 ran all 490 existing tests successfully with 201 upstream SDK deprecation warnings. Wheel SHA-256 was `5a7f02148a7f80938b3a9e58a7cbf3181f5371dedd3b00d586e24a9ed247ce12`. These are current-package tests, not cloud acceptance for the proposal.
- Compiled all six design examples, including top-level await. Bound all seven client resource calls to the installed signatures after removing only the proposed Sandbox launch size arguments. `python scripts/check_docs.py` and `git diff --check` passed. The optional historical research pack is absent from this checkout.
- No production package, migration guide or cloud resource was changed. Actual multi-size provisioning, loss of real provider receipts, isolation of late writes, and instance-source lookups after template deletion still require implementation and a live end-to-end run.
