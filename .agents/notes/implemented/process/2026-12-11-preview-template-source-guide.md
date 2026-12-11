# Preview template selection in the Python and Go guides

## Problem

The shared design limited direct launch by a physical template ID to clients configured only with a Team API Key. It also named a removed Go pagination method. The Python selection guide omitted recovery by snapshot ID.

## Decision

Maintain the existing [multi-size design](../../../design/多规格模板与批量操作设计.md). Describe how each source, an explicit size and template-read permissions affect the public call.

## API design

A physical ID with both size fields omitted launches that template directly. A verified managed selection uses the selected member for the launch and exposes the default member ID in its receipt. Snapshot ID and snapshot name are separate inputs. Go readers advance from the page returned by `List`.

## Alternatives considered

Looking up every physical ID would require permissions currently unnecessary for a direct launch. The guide follows the existing behavior in both SDKs.

## Dependencies

The preview SDKs share the Team sandbox service and the regional POP template API. Their user guides use the spelling and return types of each SDK.

## Test strategy

Exercise the existing local template-selection, snapshot and pagination cases. Check the two snapshot inputs in each selection guide and the documented resource calls in both SDKs. Run the file-path and Base64 examples locally with the same UTF-8 input and `cp65001` encoding used in the Go reference.

## Acceptance criteria

A reader can select a physical member, use a public template name, recover by either snapshot selector, identify the source of the returned template identifier and continue a page using their SDK.
