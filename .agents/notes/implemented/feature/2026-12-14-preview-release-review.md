# Creation receipts and release checks

[Issue 153](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/issues/153) covers a creation receipt that could lose the service-assigned identity. An empty requested ID is sent unchanged and supplies no expected identity for comparing the reply. Both clients keep a returned ID on success and expose a verified ID if a later receipt field fails. A conflicting nonempty identity or Team still rules out identifying a cleanup target.

The pagination guide links the eight page types to their method references. This keeps one definition of the fields, types and omissions for each resource. The template runtime internet flag is optional and boolean.

Live tests distinguish a missing resource from an unrelated 404 returned before a lookup. Hourly usage checks request 24 complete UTC hours to exercise a populated result and still verify the interval, metric name and nonempty groups. These test conditions do not alter SDK requests. Verification belongs in the pull request and CI.
