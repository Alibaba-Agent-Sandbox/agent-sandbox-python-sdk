# Keep five service management tasks in native POP

Status: implemented

## Problem

The target SDK still exposed dedicated service-management resources that the product owner had assigned to native POP. The earlier and December control implementations had different sets of those wrappers.

## Decision

Direct custom domains, resource groups, standalone tags, metrics and resource usage to their native APIs on both SDK versions.

## API design

The SDK exposes nine resource families through synchronous and asynchronous bindings. Remove custom-domain methods and dedicated request and response types. Remove standalone metric and usage clients wherever present. Resource-owned fields continue to follow their contracts, including resource-group filters, snapshot tags, quota usage and template registry certificate settings. FileContent remains available for general file conversions.

## Alternatives considered

Hiding the entries only in documentation would leave callable runtime methods and editor suggestions. Removing every field with a similar name would also remove supported parts of other resource operations.

## Dependencies

Each implementation filters its own generator input. The native service definitions retain all operations.

## Test strategy

Regenerate the compiled SDK, compare retained operation contracts and signatures, inspect installed clients and stubs, and run the installed-wheel suites on Python 3.10 and 3.12.

## Acceptance criteria

The installed SDK and stubs expose 46 control operations and the same nine resource families in both calling modes. The five standalone management clients are absent. Native service access remains available independently of the SDK.
