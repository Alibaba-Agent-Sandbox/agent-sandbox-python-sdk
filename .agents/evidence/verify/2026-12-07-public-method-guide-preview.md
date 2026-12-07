# Preview guides for method arguments and results

Documentation baseline `5abf8fc`. Checks ran on the edited guides before submission.

- Ran `python scripts/check_docs.py` and `git diff --check`. The optional historical input pack is absent.
- All 92 method names from the previous reference have input and output sections and a direct call. Matched the 46 control methods with 92 installed sync/async signatures (287 parameter occurrences including common options), the 25 instance methods with 50 signatures, and 21 helpers with 28 signatures. An independent check matched the exact control parameter order. The 17 unsupported keyword occurrences are marked for omission. Across the method book and three task guides, all 97 recorded example output blocks remain represented. File restore follows write, capture and read on the restored instance.
- Deletion examples use the record for the deletion operation itself. The three cases whose stored receipts printed only the Python type and HTTP metadata retain those values. Status observations from a later resource query are distinct operations.
- Syntax-checked 112 Python examples and three shell snippets across the five guides, both READMEs and the examples index. Re-executed 11 local template/file helpers and compared their stdout with the documentation.

No new cloud calls were made for these editorial changes. Existing cloud observations retain their original service, region and SDK scope.
