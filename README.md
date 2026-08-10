# power-automate-package-editor-skill

An [Agent Skill](https://agentskills.io) for creating and editing Power Automate cloud flow `.zip` packages without any Microsoft API access.

## What it does

- **Create** new flow definitions and package them as import-ready `.zip` files
- **Inspect** exported flow zips — see triggers, actions, connectors, connection references
- **Validate** zips before import to catch structure errors early
- **Extract** zips for manual editing of the WDL definition
- **Repack** edited directories back into valid import packages
- **Replace** environment references (SharePoint URLs, list names, tenant strings) for tenant migration

All operations are local file + JSON + zip manipulations. No network calls, no authentication, no API access. The user imports produced `.zip` files via Power Automate > My Flows > Import > Import Package (Legacy).

## Install

```bash
# From this repo (local)
npx skills add . --skill power-automate-package-editor

# Or from GitHub (once published)
npx skills add <owner>/power-automate-package-editor-skill --skill power-automate-package-editor
```

## Skill structure

```
skills/power-automate-package-editor/
├── SKILL.md                          # Skill entry point
├── spec.md                           # Intent, boundaries, script contracts
├── scripts/flowkit.py                # CLI: new, inspect, validate, extract, repack, replace, help
├── references/
│   ├── package-structure.md          # Both zip variants, field-by-field reference
│   ├── wdl-action-recipes.md         # WDL schema, trigger/action types, connector recipes
│   └── import-procedure.md           # Portal import steps + common failures
└── tests/
    ├── behavioral-tests.json         # 9 BDD contracts
    ├── adversarial-tests.json        # 8 boundary attacks
    └── test-flowkit.py               # 37 acceptance tests (pass^k = 10/10)
```

## Requirements

- `python3` 3.6+ (stdlib only — no pip packages needed)
- If Python is not installed: `uv` can install it (`uv python install`), or download from python.org
- Cross-platform: works on macOS, Linux, and Windows

## License

MIT