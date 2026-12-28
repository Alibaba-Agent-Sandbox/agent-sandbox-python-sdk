# Preview user workflows

Status: implemented

## Problem

Readers following the published-tag links could miss guidance for features in the current source. Rerunning the original keyed creation example generated a new key and changed the request metadata. The PrivateLink guide also started from an existing instance, leaving the create-and-delete path to be assembled from other pages.

## Decision

Link the current-source installation to the three tasks from both READMEs. Show how to create and clean up a test instance or connect to an existing one through PrivateLink. Give readers a paginated metadata lookup for an uncertain creation and separate the one-time preparation of a keyed creation from sending that saved request. Specify what to check after running the template's pre-stop command.

## API design

The examples use the existing Python methods and parameters. Gateway enablement governs idempotency. PrivateLink endpoint access and source VPC restrictions use the cloud service's documented configuration.

## Alternatives considered

An SDK retry helper would do little for callers on public gateways without deduplication. A separate tutorial for each operation would duplicate credential and setup instructions.

## Dependencies

[PrivateLink setup](https://help.aliyun.com/zh/agent-sandbox/access-the-sandbox-instance-through-the-private-network), [inbound access restrictions](https://help.aliyun.com/zh/agent-sandbox/restrict-sandbox-access-to-bound-vpcs), and [Express E2B compatibility](https://help.aliyun.com/zh/agent-sandbox/e2b-compatibility-explanation).

## Test strategy

Run the doc checker and use the installed preview build to exercise the examples against local HTTP fixtures. Use the earlier Hangzhou runs to establish the observed cloud behavior.

## Acceptance criteria

A reader can choose the correct SDK source, identify the inputs and credentials for each task, verify the result, and release the resources they created. Retrying from a saved request retains the original key and body.
