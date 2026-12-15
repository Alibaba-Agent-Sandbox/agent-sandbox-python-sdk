# Preview credentials and template onboarding

Status: implemented

## Context

Users need a complete path from installing the Preview SDK to configuring access,
creating a template, selecting an instance size and releasing their resources.
The existing guide assumed knowledge of credential sources and left several
initialization examples incomplete.

## Decision

Expand the configuration and template-to-sandbox guides with AccessKey, STS,
Team Key and combined initialization; read-only configuration checks; regional
address meanings; private image authentication; size selection and independent
detail reads; and cleanup by known IDs. Keep credentials out of examples and
distinguish template creation from build readiness and successful cleanup.

Keep installation pinned to `v0.0.1-preview`. The online README links to the
maintained Preview guides on `main` so documentation corrections are discoverable.
The existing release, tag, package version and package metadata remain unchanged.

## Rationale

Readers should know which credential and RAM action their task requires before
making a request. Complete examples must use the published API, explain their
cloud effects, and preserve service errors instead of promising universal success.

## Scope

Both README languages, the guide index, configuration, template-to-sandbox
tutorial and example setup. The [Go SDK guides](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-go-sdk/tree/main/docs)
cover the same tasks using Go types and error handling. No runtime, public
parameters, dependency versions or cloud resources change.

## Alternatives

Do not add a credential helper, implicit Key creation, new SDK restrictions or
another example framework. Do not replace historical cloud output with synthetic
test results. Existing resource references, license, contribution and issue
reporting entry points remain the source for their respective tasks.

## Validation

Documentation, local links, generated-interface checks and paired guide/field
checks pass. Fourteen Python blocks parse with Python 3.10 syntax. Five client
initialization variants run against the installed release-tag package; six local
HTTP GETs with synthetic credentials verify signatures, STS, Team Key selection,
pagination parameters and request IDs. Independent review corrected misleading
Key retrieval and cleanup wording. Required repository CI runs on the PR.

## Consequences

This is a documentation update for the published Preview. Local fixtures are not
cloud verification; no additional cloud tests or release publication are claimed.
Detailed check output remains outside the checkout and is summarized in the PR.
