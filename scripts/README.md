# SDK contract tooling

Run `python scripts/generate_control_sdk.py --check` to compare the public resource classes, models and typing stubs to the checked-in [control projection](../specs/control-2026-12-15.json). To regenerate, omit `--check`. With the original file available, `python scripts/project_control_contract.py '/path/to/openapi (3).json' --check` verifies the complete projection and its source identity.

Run `python scripts/project_native_templates.py /path/to/sandbox-api.json --check` with the current Sandbox/2026-08-20 metadata to verify the five current-service template operations and the [preview public extensions](../specs/preview-control-extensions.json). The check compares every published operation, its full responses and its referenced schemas with the reviewed catalog. Writing the generated files requires the exact pinned source.

The public projection governs Python method signatures and structures. Preview adds the current-service name prefix, Team and template plans, source image registry and image-copy settings from its native extension projection. The SDK sends current Sandbox and POP requests through their private adapters. [Contract sources](../specs/README.md)

`python scripts/check_docs.py` verifies maintained links and regenerates the public interface in check mode. Additional historical design comparisons run when the original research pack is present. The distribution runs independently of these scripts and research files.
