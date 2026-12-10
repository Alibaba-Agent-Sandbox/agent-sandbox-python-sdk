# Template sizing in preview parameter tables

Status: implemented

## Problem

Three separate CPU and memory tables made readers look outside the method's input list to find where to set the size.

## Decision

List the two size fields under `runtime_config` in the `Template.create` and `Template.update` argument tables. Describe the inherited size on the two template selector rows in `Sandbox.create`. In routine setup instructions, identify the template type or runtime capability only where it affects the call.

## API design

`runtime_config` is a dictionary. Ordinary templates accept either size key independently. Both sandbox creation signatures take a template selector.

## Alternatives considered

Listing CPU or memory as independent sandbox creation arguments would describe a call the preview rejects.

## Dependencies

The preview control signatures and request validators define the accepted inputs. The Markdown guide owns the field descriptions.

## Test strategy

Compare the rendered input rows with both Python interfaces and exercise the documented size values locally.

## Acceptance criteria

Each of the three methods has one input table. A reader can find the size from either template selector and copy the nested keys from the template methods. See the [verification record](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/299b313e050566987d5028d4df3d6b16475ebc17/.agents/evidence/verify/2026-12-08-preview-template-sizing-rows.md).
