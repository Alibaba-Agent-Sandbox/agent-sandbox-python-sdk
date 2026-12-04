# Preview license distribution verification

Local verification on 2026-12-04 used Linux x86_64, uv 0.11.28 and Hatchling 1.28.0 on the Apache-2.0 patch based on `6f573b6f6b47debad23cae1aa53b13c915948f40`. The package version was `0.0.1rc0`.

## Source text and metadata

Downloaded the [Apache Software Foundation's license text](https://www.apache.org/licenses/LICENSE-2.0.txt). Byte comparisons against the checkout, the sdist and the wheel all matched. Each copy had 11,358 bytes and SHA-256 `cfc7749b96f63bd31c3c42b5c471bf756814053e847c10f3eb003417bc523d30`.

`uv build --out-dir "$ARTIFACT_DIR"` built the sdist, then built the wheel from that archive. Python's `tarfile` and `zipfile` read each license member. `email.parser.BytesParser` independently read the headers from the sdist's `PKG-INFO` and the wheel's `METADATA`. Both had Core Metadata 2.4, `License-Expression: Apache-2.0` and exactly one `License-File: LICENSE` header.

| Archive | License member | Archive SHA-256 |
| --- | --- | --- |
| Source distribution | `agent_sandbox_python_sdk-0.0.1rc0/LICENSE` | `689861b3fcb21758204beea1e121b0f4553bf763700895cd290ce70f68f72202` |
| Wheel | `agent_sandbox_python_sdk-0.0.1rc0.dist-info/licenses/LICENSE` | `39f6390b1b70a5c98d016f28a47cfda99a22dbe25ec9b549ec6122d7686f34fb` |

## Installed wheel

For each interpreter, `uv sync --locked --group dev` populated a fresh external virtual environment. `uv pip install --no-deps --reinstall` installed the built wheel over the editable distribution. From outside the checkout, `python -I -m pytest -q -p no:cacheprovider "$CHECKOUT/tests"` exercised the installed distribution, including the license regression.

| Python | Local suite | Exit |
| --- | --- | --- |
| 3.10.20 | 296 passed | 0 |
| 3.12.15 | 296 passed, 164 upstream datetime deprecation warnings | 0 |

The docs checker validated the links from both READMEs. Original research-input checks were skipped in the standalone checkout. No cloud API or package publication was involved.
