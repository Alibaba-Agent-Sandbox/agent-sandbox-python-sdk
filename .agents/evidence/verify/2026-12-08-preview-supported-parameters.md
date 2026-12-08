# Preview method arguments

Reviewed the [preview guide](../../../docs/preview-methods.md) against the installed `0.0.1rc0` package on Python 3.12.15 with E2B 2.51.0. The comparison revision was `c894158085000047deff187c02bfe14c995067ff`.

| Check | Result |
| --- | --- |
| Method tables | 88 argument tables contain 392 actual keyword or positional parameter entries. 119 are required in their indicated calling mode and 273 are optional. Nested tag fields are documented under their parent list. |
| Signature comparison | Checked 46 bound control methods in both sync and async forms and compared required positions against Python defaults. An independent reviewer checked the data methods, handles and local helpers against the installed package. The three required callbacks appear only on their respective asynchronous calls. |
| Preview controls | Ran the public request validation and the preview adapters for all 17 omitted unsupported control arguments. Tested a valid alternative for template sources, size configuration and sandbox updates. The Layer-only `qos=None` produces the same request as omission. File write metadata flags that cannot set custom metadata on this Express service are hidden for both writing methods. |
| Conditional inputs | Checked source exclusivity, template and quota patches, four storage choices, and the two required mount values for volume updates. Verified that an empty list can clear template VPC bindings on update, whereas explicitly sending null there raises an error. Read the original POP descriptions for the snapshot/cache page limits and Team Key VPC settings. |
| Examples and outputs | All 103 Python examples compiled. Compared all example code, 100 output blocks and 112 return-field tables byte for byte with the baseline. |
| Formatting regression | In an isolated checkout, the documentation checker rejected both the old table heading and a reinstated “请省略” status. |
| Repository checks | `python scripts/check_docs.py` validated 101 Markdown files and 472 links and anchors. `python scripts/generate_control_sdk.py --check` and `git diff --check` passed. The installed wheel passed all 490 existing tests outside the checkout, with 201 warnings. |

The three reviewers checked the original guide and the revised tables independently. The checks exercised local argument handling, including mode-specific callbacks and version-dependent file transfers. This documentation change made no cloud calls.
