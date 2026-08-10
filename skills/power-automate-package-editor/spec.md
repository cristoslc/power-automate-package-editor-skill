# power-automate-package-editor specification

## What it should do

- Create new Power Automate cloud flow definitions from natural-language descriptions and package them as import-ready `.zip` files (the "Package (.zip)" / legacy import format used by make.powerautomate.com).
- Edit existing exported flow `.zip` packages: extract, modify `definition.json` / `manifest.json` / `connections.json`, repackage, and validate.
- Validate that a `.zip` conforms to the Power Automate legacy package structure before the user attempts import (catch the "Something went wrong" class of failures early).
- Inspect a `.zip` and report the flow's triggers, actions, connectors, and connection references in a readable summary.
- All authoring and editing happens against the **zip interchange format only** — no Microsoft Graph API, no Dataverse Web API, no `az login`, no OAuth tokens, no network calls to Power Platform. The user imports the produced `.zip` through the Power Automate portal UI manually.

## What it must NOT do

- Must NOT call any Microsoft API (Graph, Dataverse, Power Platform, Power Automate management).
- Must NOT require or attempt Azure CLI authentication, Entra auth, or any OAuth flow.
- Must NOT deploy, activate, enable, disable, or delete flows on behalf of the user.
- Must NOT read or write connection secrets, credentials, or tokens.
- Must NOT touch solution-scoped `.zip` exports (the `solution.xml`-based format) — only the non-solution "Package (.zip)" legacy format. Solutions are a different structure and out of scope.
- Must NOT modify files outside the working directory the user points the skill at (no editing the user's repo, no writing to `~/.config`, no global state).

## Boundaries

- **Owns:** the skill directory itself, and any output directory the user explicitly specifies (default: a `./out/` folder relative to the input zip or current working directory).
- **Reads but never writes:** the user's input `.zip` files (operate on copies/extracted temp dirs, never mutate the original archive in place).
- **Forbidden:** `~/.config/`, `~/.agents/`, any `.git/` directory, any path the user did not explicitly provide.

## Zip package structure (the contract this skill operates on)

Verified against Microsoft docs (learn.microsoft.com/power-automate/export-import-flow-non-solution) and the PyPowerAutomate library source (github.com/NTT-Security-Japan/PyPowerAutomate). Two structural variants exist in the wild — the skill must handle both:

### Variant A — Microsoft.Flow nested layout (most common for non-solution exports)

```
<FlowName>_<Timestamp>.zip
├── manifest.json                          # package-level: resources, displayName, description, createdTime, deps
├── connections.json                        # optional — connection references + dataSources
└── Microsoft.Flow/
    └── flows/
        └── <FlowGUID>/
            ├── definition.json             # core WDL: $schema, triggers, actions, parameters
            ├── flow.json                   # optional — metadata: displayName, state, definitionSummary
            ├── apisMap.json                # optional — api name → resource uuid
            └── connectionsMap.json         # optional — connection name → resource uuid
```

### Variant B — PyPowerAutomate-style layout (generated, import-compatible)

```
<DisplayName>.zip
├── manifest.json                          # package schema 1.0, details, resources map
└── Microsoft.Flow/
    └── flows/
        ├── manifest.json                  # flowAssets.assetPaths
        └── <uuid>/
            ├── definition.json
            ├── apisMap.json
            └── connectionsMap.json
```

Both import successfully via My Flows → Import → Import Package (Legacy). The skill must detect which variant an input zip uses and preserve its structure on repack.

## Scripts

- `scripts/flowkit.py` — the single CLI entry point for all zip operations. Subcommands:
  - `new <displayName> [--out <dir>]` — scaffold a new flow package skeleton (empty trigger + manifest), write a `.zip` to `--out` (default `./out/`).
  - `inspect <zip>` — extract to temp, parse JSON, print a human-readable summary: display name, triggers, actions (tree), connectors referenced, connection references, package variant (A or B). Exit 0 on valid package, exit 1 on invalid structure with a diagnostic.
  - `validate <zip>` — same parsing as `inspect` but silent on success; prints only errors. Exit 0 = valid, 1 = invalid.
  - `extract <zip> [--out <dir>]` — extract the zip to `--out` (default `./<zip-basename>-extracted/`) for manual editing. Leaves the original zip untouched.
  - `repack <dir> [--out <zip>]` — repack an extracted directory back into a `.zip` preserving the detected variant. Validates structure before zipping. Refuses to repack if `definition.json` is missing or invalid JSON.
  - `replace <zip> --find <str> --replace <str> [--out <zip>]` — extract, run a literal string replace across all `.json` files (for env migration: SharePoint URLs, list names, tenant strings), validate, repack. Never touches `manifest.json` GUIDs or resource IDs.
  - `help` — print usage.
  - All subcommands exit 0 on success, non-zero on failure with a stderr message. No network calls. No auth. Pure local file + JSON + zip operations.
  - Inputs: file paths (zip or directory) and string flags. Outputs: files on disk, stdout summaries. Errors: stderr + non-zero exit.