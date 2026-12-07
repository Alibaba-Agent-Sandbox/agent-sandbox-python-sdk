# Preview guides for method arguments and results

Documentation baseline `5abf8fc`. Checks ran on the edited guides before submission.

- Ran `python scripts/check_docs.py` and `git diff --check`. The optional historical input pack is absent.
- Compared 92 method entries, 199 parameter names and types, and 97 output blocks with the prior reference. For the three deletion examples, the type comes from the deletion and the named error comes from the recorded follow-up read of that same resource. The 17 unsupported keywords remain listed with an instruction to omit them. Reviewed the write, snapshot, restore and independent read order.
- Compiled 116 Python and checked three shell snippets across five user guides, both READMEs and the examples index. Re-executed 11 local template/file helpers and compared their stdout with the documentation.

No new cloud calls were made for these editorial changes. Existing cloud observations retain their original service, region and SDK scope.
