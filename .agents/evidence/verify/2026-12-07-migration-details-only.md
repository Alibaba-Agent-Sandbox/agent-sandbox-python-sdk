# Upgrade guide without the category overview

The reviewed bases were release `30295ee` and candidate `5271ae3`.

- A byte comparison from the detailed section heading through the end of the file preserved the entire section from each base.
- An HTML parser counted one table, 48 unique method anchors, and two cells in each method row. The text retained all 45 compatibility markers. Both branches have identical guide bytes.
- Repository document checks and `git diff --check` passed on both scoped changes.

Validation covers documentation and its contributor instructions. No runtime behavior or cloud operation was exercised by this change.
