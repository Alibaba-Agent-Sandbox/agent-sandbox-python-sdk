# Complete upgrade overview coverage

## Scope

The release-document source was [0.0.1 at 9a7a070](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/9a7a0709bf4a35e7225616e9feab015422e8830c/docs/versions.md). The corresponding [December SDK branch at ac3804c](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/ac3804c4b746a319402c063b079b75b962e46dcc/docs/versions.md) contained the same bytes. The original detailed comparison already had 46 control methods and two constructors. This review checks how that content is represented at the top of the page.

## Results

- PASS. Independently inventoried 48 methods and constructors and 577 field entries including nested fields. Three reviewers compared the overview against Sandbox and initialization (10 entries), Template/Team/ApiKey (16) and the five other resource families (22). A second reviewer independently challenged each group's omissions, classifications, conditions and wording. The cross-reference below identifies the field entries used by each row.
- PASS. The overview contains 122 potentially incompatible changes across 45 methods or constructors and 229 enhancements or compatible changes across 46. The union is 48. Each of the 137 field entries that contains a risk is covered in the risk section. Category counts can overlap for a given method or field.
- PASS. Confirmed the important qualifications with the previous audit and supplied OpenAPI: the source of a snapshot or instance, per-snapshot retention support, the timeout used for envd discovery, optional status-reason fields, and the operation-level bounds on quota memory. Separate rows cover the obsolete Team/Key cursors and removal of the preview SDK's 10,000-page limit. The observable successful business code in a payload is distinct from the HTTP status.
- PASS. Parsed the rendered document both with cmark-gfm and with the GitHub Markdown API. Both have two tables, one row per overview entry, the expected emphasis, 48 distinct same-page method targets, and links to both categories and the parameter table. Apart from the same-page link targets added to the method cells, the detailed table is byte-for-byte equal to the previously reviewed one. The original two-cell overview, a removed change row and an incorrectly emphasized enhancement each failed the check.
- PASS. `python scripts/check_docs.py` and `git diff --check` on both destinations. These are documentation checks. The public checkouts omit optional historical design inputs; no cloud requests, new SDK build or package publication were required for this change.

The checked UTF-8 bytes of `docs/versions.md` have SHA-256 `c2c407feb4725abe8862a4191deaa1e71d4e55c66891c1fa222bb0b429d7e51f` on both destination branches. The [field audit](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/9a7a0709bf4a35e7225616e9feab015422e8830c/.agents/evidence/verify/2026-12-07-upgrade-field-audit.md) records the separate SDK and original OpenAPI comparison.

## Per-method cross-reference

Number the field bullets within each method in the detailed table from one, top to bottom, including nested fields. Each space-separated entry below corresponds to one overview row for the given category and method, in displayed order. A plus sign groups field numbers covered by the same row. A repeated number records distinct outcomes of the same field, for example a wider value range and a stronger presence guarantee.

| Method | Potentially incompatible | Enhanced or added |
| --- | --- | --- |
| `AgentSandbox(...)` | 1 2 3 4 5 5 | 5 |
| `client.Sandbox.create` | 23 24 25 25 40 41+42+43+44+45 46 50 51 54 56 57 | 1 2 3 4 5+6+7 8+9+10+11 12+13+14+15+16+17+18 12+19+20 12+21+22 23 24 26 27 28 29 30 31 32+33+34 35+36 37+38+39 46 46 47+48+49 52+53+54+55 58+59 |
| `client.Sandbox.connect` | 15+16+17+18+19 20 24 25 28 30 31 | 1 2 3 4 5 6 7+8+9 10+11 12+13+14 20 20 21+22+23 26+27+28+29 32+33 |
| `client.Sandbox(connection=...)` | 1 | 2 |
| `client.Sandbox.get_info` | 15+16+17+18+19 21 21 21 23 25 26 | 1 2 3 4+5+6 7+8 9+10+11 12+13+14 20 22+23+24 27+28 |
| `client.Sandbox.list` | 6 19+20+21+22+23 28 30 32 33 | 1 2+3+4 5 5 7 8 9 10 11+12+13 14+15 16+17+18 24 25+26 27 29+30+31 34+35 |
| `client.Sandbox.update` | 5 5 | 1 2+3+4 6 6 7 8+9+10+11+12 13 14 15+16 17+18 19 20+21+22+23+24+25 26 27 28 29+30+31 32+33 34+35+36 37+38+39 |
| `client.Sandbox.pause` | 2 | 1 3+4+5 |
| `client.Sandbox.kill` | 1 | 2+3+4 |
| `client.Sandbox.allocate_l4_endpoint` | 1 | 2+3+4 |
| `client.Template.create` | 45 | 1 2 3+15 4+5+6 7+8+9+10+11+12 13 14 16 17 18+19+20+21 22+23 24+25+26+27+28 29+30+31 32+33+34 35+36 37+38+39 40 41+42+43+44 45+46+47 |
| `client.Template.get_info` | 3 7 8 11 | 1 2 4 5 6 9+10 11+12+13 |
| `client.Template.list` | 1 9 10 3 13 | 2 4 5 7 8 11+12 6 |
| `client.Template.update` | 2 78 79 | 1 2 3 4+5+6 7 8 9+10+11+12+13 14+15+16 17 18+19+20 21+22+23 24 25+26+27+28 29+30+31+32 33+34 35 36+48 37+38+39 40+41+42+43+44+45 46 47 49 50 51+52+53+54 51 55+56 57+58+59+60+61 62+63+64 65+66+67 65 68+69 70+71+72 73 74+75+76+77 79+80+81 |
| `client.Template.delete` | 2 3 | 1 3+4+5 |
| `client.Team.create` | 3 | 1 2 3+4+5 |
| `client.Team.get_info` | 4 | 1+2 3 4+5+6 |
| `client.Team.list` | 2 3+4+5 6 8 9 10 | 1 2 7 |
| `client.Team.update` | 3 | 1 2 3+4+5 |
| `client.Team.delete` | 1 2 | 2+3+4 |
| `client.ApiKey.create` | 2 3 | 1 3+4+5 |
| `client.ApiKey.get_info` | 1 3 4 | 2 4+5+6 |
| `client.ApiKey.list` | 2 3+4+5 6 8 9 10 | 1 2 7 |
| `client.ApiKey.update` | 2 4 5 | 1 3 5+6+7 |
| `client.ApiKey.reset` | 2 4 5 | 1 3 5+6+7 |
| `client.ApiKey.delete` | 2 3 4 | 1 4+5+6 |
| `client.Quota.get_info` | 1 2 | 2+3+4 |
| `client.Quota.list` | 1 2 | — |
| `client.Quota.update` | 2 4 | 1 3 4+5+6 |
| `client.Quota.delete` | 1 2 | 2+3+4 |
| `client.Volume.create` | 10 | 1+2 3+4+5+6 7+8+9 10+11+12 |
| `client.Volume.get_info` | 10 | 1+2 3+4+5+6 7+8+9 10+11+12 |
| `client.Volume.list` | 1 2 | 3+4 5+6+7+8 9+10+11 |
| `client.Volume.update` | 15 | 1 1 2+3+4+5 2 6+7 8+9+10+11 12+13+14 15+16+17 |
| `client.Volume.delete` | 1 2 | 2+3+4 |
| `client.Snapshot.create` | 3 4 | 1 2 4+5+6 |
| `client.Snapshot.get_info` | 1 | 1+2+3 |
| `client.Snapshot.list` | 1 3 | 2 |
| `client.Snapshot.delete` | 1 2 3 | 3+4+5 |
| `client.TemplateCache.create` | 1 | 1+2+3 |
| `client.TemplateCache.get_info` | 1 | 1+2+3 |
| `client.TemplateCache.list` | 2 3 | 1 |
| `client.TemplateCache.delete` | 1 2 | 2+3+4 |
| `client.WarmPool.create` | — | 1+2+3+4+5+6+7+8 9+10+11 |
| `client.WarmPool.get_info` | — | 1+2+3 |
| `client.WarmPool.list` | 1 2 | — |
| `client.WarmPool.update` | — | 1+2+3+4+5+6+7+8 9+10+11 |
| `client.WarmPool.delete` | 1 | 2+3+4 |
