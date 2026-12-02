# SDK implementation

Follow the [implementation decision](../.agents/notes/implemented/feature/2026-12-02-python-sdk.md). Use the single import package `agent_sandbox_sdk`. Maintain genuine sync and async entry points.

Change generated control files through their checked-in generator and inputs. Preserve all official wire field locations, optionality, explicit nulls, response identities and credential scopes. Reuse the pinned E2B implementation for commands, PTY and files. Sandbox construction from an existing result is local. Binding must not create, resume or stop a remote instance. Add observable tests for behavioral changes.
