# Control contract tooling

The source for the target release is the public 2026-12-15 contract projection in `specs/control-2026-12-15.json`. It preserves operation IDs, wire names, input and output shapes, success codes, security schemes and the SDK exposure flags. The original OpenAPI can contain gateway deployment settings. Keep it in the design workspace.

The compiler applies the service exposure flags and the SDK's resource scope before generating methods and models. See the [control contract sources](../specs/README.md) for the resources managed directly through POP.

Run these commands from a clean checkout. The first compares the generated runtime, public models and type stubs with the projection. The second also checks maintained documentation links.

```sh
python scripts/generate_control_sdk.py --check
python scripts/check_docs.py
```

For a contract revision, first compare the exact unmodified source with its public projection using `python scripts/project_control_contract.py '/path/to/openapi.json' --check`. To adopt a new revision, review its incoming hash and public schema, update the versioned projection, regenerate with `python scripts/generate_control_sdk.py`, then verify the frozen signed HTTP cases and installed SDK. A wheel uses only the compiled contract.

The earlier research generators and author-maintained design describe their original inputs. Their reproducibility checks run in the historical design workspace.
