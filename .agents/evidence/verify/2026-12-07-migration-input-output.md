# Python field comparison

The release-branch change from `8f3f5f6` touches the shared migration guide and engineering records.

- Both installed SDKs expose the 20 resource methods and the constructor in the field-difference table. Cross-checked the Template result paths and the two Snapshot keywords. The preview adapter only fills the template ID on successful template creation.
- Compiled the 14 Python examples in the branch's public documentation and checked both shell snippets. The polling example distinguished running, resuming, terminated, 404, 403 and 503 with both installed SDKs.
- `python scripts/check_docs.py` and `git diff --check` passed. The optional original research pack is not present in the public checkout. Compared both destination migration files byte for byte.

These are documentation and local behavior checks. No new cloud operations or package publication.
