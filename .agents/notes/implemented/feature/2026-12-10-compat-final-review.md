# Preview-to-0.0.1 compatibility doc final review

Status: implemented

## Problem

The method-by-method upgrade table omitted the nine TemplateCache and WarmPool methods that the December contract exposes but preview removed, marked the Template.update `qos` receipt unconditionally required, and claimed a preview 100-item page cap for Snapshot.list that the SDK does not enforce. The December target implementation (PR #19) also had to land on `0.0.1`, which still carried the older SbxGW draft.

## Decision

Restore the nine cache/pool methods as compatible additions (no breaking marker, no bold): preview removed them and the December target exposes them per the supplied contract. Mark `qos` required for ordinary templates and omitted for Layer, matching create/get_info/list. State that Snapshot.list `max_results` defaults to 20 with no SDK 1-100 cap (only Team/APIKey use the numbered-page cap). Merge the December target onto `0.0.1`, taking the December implementation for conflicting generated files and the corrected December table for `docs/versions.md`.

## API design

One row per changed public method or constructor. Group by input/output, then added/removed/adjusted. Bold only incompatible clauses; mark caller-visible breakage with the incompatible-change marker. The added group includes parameters present in the preview signature but only usable in 0.0.1. Multi-profile template changes are excluded from this table.

## Alternatives considered

Omitting the cache/pool methods would hide a real preview-to-target difference. Keeping the old draft on `0.0.1` would make the table describe an implementation that branch does not carry.

## Validation

Local generator, documentation and full test checks on the merged tree; no new cloud resources this round.
