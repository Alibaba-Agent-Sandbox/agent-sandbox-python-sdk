# Release-branch user guides and migration by Python method

Documentation baseline `c36bb17`. Checks ran on the edited guides before submission.

- Ran `python scripts/check_docs.py` and `git diff --check`. Both passed. The original optional design pack is absent from the public checkout.
- Compiled 14 Python blocks and checked the syntax of two Bash blocks across the two READMEs, four guides and examples index. The Chinese and English quickstarts use the same code. Manually checked the running instance and the required connection arguments against this branch.
- Checked the 25 resource methods plus the constructor listed in the migration table against the installed preview and December SDKs. Both expose the documented Template/Snapshot keywords. Reviewed the preview unsupported-argument checks, the recorded template ID and the December PublicTemplate and PublicTemplateStatus required fields.
- Exercised the guide’s polling function with each installed SDK. Running and resuming returned false, terminated and 404 returned true, and 403 and 503 propagated. The two destination copies of the migration guide have the same bytes.

No new cloud calls were made for these editorial changes. Existing cloud observations retain their original service, region and SDK scope.
