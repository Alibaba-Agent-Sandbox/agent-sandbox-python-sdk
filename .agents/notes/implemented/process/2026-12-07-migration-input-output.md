# Migration table field layout

Status: implemented

## Problem

A caller looking up a method had to read sentences about other calls to identify its inputs and return fields.

## Decision

Put changed inputs and outputs in the method row. Group shared credential and pagination requirements once. The main method references carry the full signature and return example.

## API design

The SDK contract is unchanged. An input present in the preview signature can still require omission.

## Alternatives considered

Showing every identical field would duplicate the method reference.

## Dependencies

The current preview adapter, December public projection and both installed SDKs.

## Test strategy

Resolve the published methods and field paths and check the runnable examples and links.

## Acceptance criteria

The Template row names the changed input and returned fields. The Snapshot row names the two newly usable inputs. [Verification](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/0a8b6f5a6ec1e12759470820954b98c272433205/.agents/evidence/verify/2026-12-07-migration-input-output.md).
