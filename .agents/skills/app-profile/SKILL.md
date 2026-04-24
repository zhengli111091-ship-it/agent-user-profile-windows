---
name: app-profile
description: Use when working on the runtime App Profile module for Mexico-market user profiling, including app-install data parsing, app tag extraction, app-focused profiling logic, or prompt/template updates tied to the App Profile flow. Do not use for behavior-event analysis, credit profiling, cross-module aggregation, or generic UI-only changes that do not affect App Profile runtime logic.
---

# App Profile

Use this skill to keep App Profile changes scoped to the app-install and app-category profiling path.

Prefer edits under `app/` for runtime code and `app/prompts/` for runtime prompt templates.
Keep changes small and avoid changing unrelated modules.

## Scripts

Use `scripts/build_prompt_input.py` to assemble prompt-ready app input from a `uid`.
Use `scripts/validate_output.py` after editing prompt logic or sample outputs.
These scripts are skill-side helpers only; detailed rules stay in `references/`.
