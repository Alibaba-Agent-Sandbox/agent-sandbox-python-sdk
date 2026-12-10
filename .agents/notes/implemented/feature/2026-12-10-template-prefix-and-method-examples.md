# Template name search and SDK result examples

Status: implemented

## Problem

Template list clients omitted the native name prefix. Encoded response bodies in Go examples also obscured the resource objects used by applications.

## Decision

Support the optional case-sensitive prefix in the preview client. Document each public method with its language-level inputs and observable result. Keep detailed execution logs outside the checkout and report check summaries in the pull request.

## API design

An empty or omitted prefix follows ordinary pagination. For a nonempty prefix, the client queries ordinary names and then the physical names of managed templates, exposes matching public names once, and carries the scan position in the continuation token. Team, tags and page size apply throughout.

## Alternatives considered

A single exact native prefix misses managed templates whose service names start with `abx_`. Scanning every template in the Team would discard the native name index.

## Dependencies

The [current regional API metadata](https://api.aliyun.com/meta/v1/products/Sandbox/versions/2026-08-20/api-docs.json) defines the prefix query. The December OpenAPI source has its own version and identity.

## Test strategy

Exercise the public client across case variants, empty filters, managed names, tag filtering and page boundaries. Check real output examples against the method and fields being demonstrated.

## Acceptance criteria

The caller can page through every matching public template and obtain the service request ID for the page, control result or service error. The method guide shows application fields and the returned values with sensitive fields redacted.
