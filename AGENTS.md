# AGENTS.md

This file is this project's agent charter, the per-project twin of the global agents constitution; the two-layer naming is ruled 2026-12-29 (`dl-20261229T155736-2563`) and defined in `~/.agents/agents-md-detail/new-project-scaffolding.md`.

> See also: [PURPOSE.md](PURPOSE.md)

## What this is

An Agent Skill repository containing `power-automate-package-editor` — a skill for creating and editing Power Automate cloud flow `.zip` packages without any Microsoft API access. The skill lives at `skills/power-automate-package-editor/`.

## Skill

- Location: `skills/power-automate-package-editor/`
- Install: `npx skills add . --skill power-automate-package-editor`
- CLI: `python3 skills/power-automate-package-editor/scripts/flowkit.py help`
- Tests: `python3 skills/power-automate-package-editor/tests/test-flowkit.py`

## Constraints

- No network calls. No API access. No authentication. The skill operates on local files only.
- Solution-scoped exports (containing `solution.xml`) are out of scope — declined with guidance.
- Original input zips are never mutated — all operations work on copies.

## Test command

```bash
python3 skills/power-automate-package-editor/tests/test-flowkit.py
```

Expected: `Results: 37 passed, 0 failed`

## Requirements

- `python3` 3.6+ (stdlib only — no pip packages needed)
- If Python is not installed: `uv` can install it (`uv python install`), or download from python.org
