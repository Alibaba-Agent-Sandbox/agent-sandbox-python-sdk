# Preview-to-0.0.1 compatibility final review verification

Date: 2026-12-10
Scope: local checks on the merged `0.0.1` tree (December target plus the corrected upgrade table). No new cloud resources.

## Merge

Merged `origin/0.0.1` (older SbxGW draft plus migration-doc commits) into the December target branch. Conflicting generated files (`_models.py`, `_control.py`, `generate_control_sdk.py`, `test_controls.py`), `docs/versions.md` and the add/add receipt records took the December side; the two README indexes were union-merged. `specs/control-2026-12-15.json` (SHA-256 `975a5c6fc57a4cb2681defcb11b06ea3768c1d6189b1ac3184aa0f51dd9cd170`) is present.

## Table corrections

- Restored nine methods as compatible additions (no breaking marker, no bold): `TemplateCache.create/get_info/list/delete`, `WarmPool.create/get_info/list/update/delete`. Preview removed them; the December contract exposes them (`PublicTemplateCache`/`PublicWarmPool` carry no required inner fields; envelopes require `code/message/requestId` and the object).
- `Template.update` output `qos`: required for ordinary templates, omitted for Layer, matching create/get_info/list.
- `Snapshot.list` input `max_results`: default 20, both versions accept a 32-bit integer, service decides page size. The preview 1-100 cap applies only to Team/APIKey numbered pages.

## Checks

- `python scripts/generate_control_sdk.py --check`: PASS, 46 public control operations, 18 sync/async resource classes.
- `python scripts/check_docs.py`: PASS (generator, reference renderer, documentation/scaffold).
- `pytest -q`: 351 passed.

## Limits

Local verification only. The December target's real-cloud acceptance remains in its own historical records; this round created no cloud resources and did not re-run live tests.
