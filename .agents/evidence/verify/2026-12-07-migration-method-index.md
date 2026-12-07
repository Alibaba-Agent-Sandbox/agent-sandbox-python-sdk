# Migration method index verification

The two input revisions were `0.0.1@1aaaa0c` and `feat/target-openapi-20261215@37a689e`. Both contained the same categorized changes. The [earlier coverage record](2026-12-07-complete-migration-overview.md) lists the fields behind each method's category membership.

- Parsed the updated Markdown table and the HTML returned by GitHub's Markdown API. Both contain two headers and one body row with two cells. The body cells contain only linked method names and separators.
- Compared the two columns with the original category membership and order. The first contains 45 distinct entries and the second 46. They cover all 48 public methods and constructors in the detailed table. Each of the 91 links resolves to the corresponding method anchor. `client.Sandbox.list` occurs once per column.
- Compared the detailed table against each input revision byte for byte. Its field descriptions, risk markers and link targets match. The two category bookmarks still resolve. Both edited guides have SHA-256 `82df941871a8cfa0e06e360275592c28a66e98f953bcea24209164d859ed0a93`.
- `python scripts/check_docs.py` and `git diff --check` passed in both worktrees. The release guide check covered 65 Markdown files and 124 local links. The candidate check covered 87 files and 185 links and verified the generated control SDK and reference. Both checkouts skipped optional comparisons against historical design inputs. The change affects documentation only.
