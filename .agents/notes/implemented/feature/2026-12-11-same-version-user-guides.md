# Same-version public API and user guide contracts

The target user guides describe the resource methods, data operations, handles, permissions and migration behavior of the target API. Use the corresponding Go and Python user tasks as the shared guide structure. Express examples and error handling through each language’s public SDK.

Run the guide comparison against the opposite SDK at a fixed revision. Inspect its public parameters, method order and actual result accessors whenever the signatures or navigation change. Test the installed wheel independently from the source checkout. Record run-specific results in CI or outside the repository.
