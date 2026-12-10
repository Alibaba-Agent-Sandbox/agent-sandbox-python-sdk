# Definition of done

Apply the gates relevant to the change. Do not substitute a documentation check for a runtime, artifact or backend requirement.

## Every change

- Scope is owned by this project; initial status/diff and existing work were inspected.
- Root and applicable local instructions, contracts and generated-file ownership were read.
- Changed public contracts and future-change markers are accurate; no new unsupported behavior is claimed.
- The appropriate index and engineering decision are current. The pull request reports the checks run, with CI artifacts or separately retained output when needed.
- Credentials, raw sensitive logs and unrelated changes are absent.
- Final links and generated-document checks pass with `python scripts/check_docs.py`.
- Results state actual scope and limitations. Required failed or unrun gates remain visible.

## Documentation / scaffold only

Verify maintained Markdown links/anchors, relevant script syntax and deterministic generated documents. Record actual commands and exits. SDK installation, product tests and cloud runs are not required to validate prose unless the change specifically makes those claims.

## Contract sources or research generators

Run the affected specialized verifiers from [scripts/README.md](../scripts/README.md) using an output directory outside the checkout. Check source identity, parameter/model coverage, nullable/omitted values and style/migration decisions as applicable. Preserve original snapshots, licenses and previous results. These checks remain static.

## SDK implementation

Verify changed observable behavior and meaningful regressions, including applicable sync/async paths. Check E2B signature/type/error fidelity or POP request/response/serialization fidelity as appropriate. Template adaptation must preserve unsupported/null/required-response behavior without synthetic success. Run the actual project lint/type/test configuration and configured CI, once present.

Packaging changes additionally require an installed-wheel check outside the source checkout and clean dependency installation from the selected lock. Dependencies must not require the CLI, siblings, repository scripts or research snapshots. Real-backend compatibility claims require a separately configured real run with results and owned-resource cleanup; mocks cannot satisfy that claim.

## Delivery

Use the owning upstream, a scoped version branch and the PR template. Record the actual remote branch and verified PR state. Wheel creation and upload to a package index are separate steps.
