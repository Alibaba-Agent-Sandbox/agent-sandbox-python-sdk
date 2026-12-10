# Run a file in a sandbox as the first SDK example

## Problem

The first example listed teams. It checked RAM access but gave a reader no sandbox, command output or example of releasing an instance.

## Decision

Use the same runnable Python program in both READMEs. A reader can start with `base` or create a template with the Base Runtime image in the Express console, wait for the build and copy the template ID. The program creates an instance, writes and runs a Python file, prints its output and releases the instance. Team listing, RAM configuration and native POP operations are covered in the existing guides.

## API design

The example uses an explicit Team API key with its matching Team ID. `client.Sandbox.create` returns the handle used for `files.write`, `commands.run` and `kill`.

## Alternatives considered

Putting `client.Template.create` in this program would prevent readers from reaching their first sandbox. That operation raises `PreviewUnsupportedError` before it sends a request. Starting with `base` also serves readers who already have a Team key and want to try running Python immediately.

## Dependencies

The example uses a Hangzhou Team and the pinned E2B data client. A custom template for this example must run Python 3. The console instructions select the public Base Runtime image.

## Test strategy

Extract the actual Python and output blocks from both READMEs. Run them against the hosted service using an installed wheel, first with the default template and then with a catalog template ID. Check command output and exit status. Query each instance independently after the script finishes.

## Acceptance criteria

Both language editions show the same program and literal output. The wheel and sdist descriptions match the Chinese README. The live example ends with the instance released. [Verification](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/299b313e050566987d5028d4df3d6b16475ebc17/.agents/evidence/verify/2026-12-04-preview-sandbox-quickstart.md)
