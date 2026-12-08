# Maintaining SDK designs

Keep one design document per topic in this directory and link it from the [design index](README.md). Give it a descriptive filename. Open with its status (proposed, accepted, or implemented) and the SDK version or service contract it covers.

Describe what callers pass and receive. For operations spanning several resources, specify which failures can be retried, how callers can confirm the outcome and what extra service calls the SDK makes. Mark dependencies that still require platform support.

Keep the decision in `../notes/` and record executed checks in `../evidence/verify/`. Link to these from the [engineering index](../README.md). Document shipped behavior in the user guides under `docs/`.

## Historical sources

The revised third design is author-maintained. Preserve its POP field names and complete envd mapping. Validate its operations against the actual contracts. The December 1 renderer describes a historical revision with different names and must not rewrite the user-edited document.

The two POP-public alternatives, their four-column comparison and prior evidence remain historical sources. Keep full design bodies independently copyable.
