# Index the preview reference by task and Python entry point

Status: implemented

## Problem

The opening table linked to broad resource sections. A reader looking for terminal input, bulk file writes or a Team key reset still had to scan the section for the method name.

## Decision

Link each named method to its parameter table or signature, example and observed output. Group applicable cloud methods, preview restrictions, instance operations and returned objects by what a reader wants to do.

## API design

The index gives the receiver separately from the method name. It distinguishes cloud template operations from the local template recipe and shows where the paginated template call reports its restriction.

## Alternatives considered

Listing generic CRUD verbs once for every resource would suggest operations the SDK does not expose, such as creating a quota or updating a snapshot.

## Dependencies

The source of each entry is the existing method section and its Python receiver. Stable explicit anchors already exist for data methods and helper objects.

## Test strategy

Resolve each index link to its method heading, compare the control entries with the installed wheel, and check that the examples and their captured outputs are preserved.

## Acceptance criteria

Each of the 93 reference entries is reached exactly once from a named method link. The six restricted controls and the applicable asynchronous forms are identifiable from the index and the method details. [Verification](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/299b313e050566987d5028d4df3d6b16475ebc17/.agents/evidence/verify/2026-12-04-preview-method-directory.md)
