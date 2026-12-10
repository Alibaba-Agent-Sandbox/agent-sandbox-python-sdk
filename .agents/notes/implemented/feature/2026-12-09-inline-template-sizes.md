# Template creation sizes and exact Sandbox selection

Status: implemented

## Problem

Specifying a file path and maintaining its JSON contents made a single SDK setting require two inputs. The preview implementation added its contents to a fixed list and could launch an instance when only CPU or memory was supplied. [Product request](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/issues/91)

## Decision

Use one optional environment variable, `AGENT_SANDBOX_TEMPLATE_PROFILES`, at template creation. A JSON array replaces the three built-in sizes. Include the requested default first and each distinct CPU and memory pair once. An unset variable or an empty string uses the built-ins. An empty array selects only the requested default.

## Public contract

`Sandbox.create` and `AsyncSandbox.create` take both size fields or neither. A single field raises `ValueError` before I/O. With explicit sizes and a template ID, read the template and launch with the matching real ID. A failed lookup or unavailable size stops the launch. The command-line example selects a size actually returned by template creation.

## Alternatives considered

A default file would make creation depend on the process's current directory or home. Only the creation input changed. The existing cloud tags still distinguish resources created together and allow the SDK to report a missing size when a list is incomplete.

## Dependencies

Python uses the standard JSON decoder and the existing regional template and instance APIs. The Go SDK shares the selection rules. [Go SDK](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-go-sdk)

## Verification

Use the public sync and async methods from an installed wheel. Check exact selected IDs, no I/O on half a pair, missing permissions, default-only creation and reads after the environment changes. In Hangzhou, start a non-default size and verify it from the running instance. [Executed checks](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/299b313e050566987d5028d4df3d6b16475ebc17/.agents/evidence/verify/2026-12-09-inline-template-sizes.md)

## Acceptance criteria

Both public Python clients follow the same rules. The configured array determines the created sizes, the original default ID remains available, and a single launch uses the selected cloud ID. Each of the seven method diagrams describes the action and its observable result.
