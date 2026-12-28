# Preview lifecycle and PrivateLink live checks

Status: implemented

## Problem

The preview guide needed clearer steps for validating private connectivity and hook execution. It also needed to make the public gateway's documented idempotency limit visible before the retry example.

## Decision

Show how a VPC client connects, verifies envd with an actual command and requests a protected business endpoint. Explain the prerequisites for a template hook and how to verify an effect after the instance is gone. Limit the retry example to gateways where duplicate suppression has been verified. Link to the service's lifecycle-event REST documentation.

## API design

PrivateLink uses a dedicated Team endpoint for Sandbox controls. POP has its own endpoint for RAM-signed requests. The SDK sends the requested idempotency header. Duplicate suppression is a gateway capability.

## Alternatives considered

Removing the idempotency option would prevent clients on gateways that explicitly enable deduplication from using it. Describing private connectivity from a generated hostname leaves DNS and data traffic unchecked.

## Dependencies

[Private network setup](https://help.aliyun.com/zh/agent-sandbox/access-the-sandbox-instance-through-the-private-network) and [Express E2B compatibility](https://help.aliyun.com/zh/agent-sandbox/e2b-compatibility-explanation).

## Test strategy

Use a fixed, installed preview wheel in an authorized Team. Compare Sandbox IDs on repeated, identical create requests. For a template hook, observe expected bytes in an independent destination after deleting the instance. Test PrivateLink from inside a VPC with no public fallback, and verify cleanup through separate reads.

## Acceptance criteria

The guide identifies supported inputs, observable results, required endpoints and service limits. An HTTP success in the public creation path alone does not grant automatic retry. Use the documented private path only with the VPC and endpoints configured for that path.
