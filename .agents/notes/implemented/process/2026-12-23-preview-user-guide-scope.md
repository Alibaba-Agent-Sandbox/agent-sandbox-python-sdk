# Preview user guide scope

Status: implemented

## Problem

The [platform review](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-go-sdk/issues/103) leaves domain management and account usage outside the default selection. The preview guides still directed readers to those tasks.

## Decision

Keep the public guide focused on templates, sandboxes, snapshots, volumes and in-instance operations. Remove the two standalone resource pages and their references from the guide index, method index, pagination and RAM instructions. Keep instance metrics and connection settings.

## API impact

This change affects documentation only. The SDK still exposes the five CustomDomain methods and ResourceUsage lookup. Authentication, types, request serialization and service calls are unchanged.

## Alternatives

Removing only the index links would leave the affected methods in permissions and pagination examples. Removing SDK bindings would change existing applications.

## Dependencies

The Python README and package documentation URL point to the maintained guide. The live test setup links to the service instructions for DNS. The original domain example decision links to the version that contains its example. The [other SDK](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-go-sdk) follows the same documentation scope. Each CI job pins a matching peer revision.

## Verification

Check both guide indexes, anchors, [method reference](../../../../docs/preview-methods.md), parameter and response tables. Compare the complete runtime method sets before filtering the six guide entries. Record results in the pull request and CI.

## Acceptance criteria

Both guides cover the same remaining tasks. The method and field checks must still detect missing documented entries, and the cross-language API check must still detect a change to any of the six SDK methods.
