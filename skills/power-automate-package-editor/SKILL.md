---
name: power-automate-package-editor
description: "Create, inspect, validate, extract, edit, and repackage Power Automate cloud flow .zip packages without any Microsoft Graph API, Dataverse Web API, Azure CLI, or OAuth access. Use when: building a new flow from a description for manual import, inspecting or validating an exported flow zip, migrating environment references (SharePoint URLs, list names, tenant strings) between tenants, or editing the WDL definition inside an exported package. Operates exclusively on the non-solution 'Package (.zip)' legacy import format — not solution-scoped exports."
license: MIT
allowed-tools: Bash Read Write Edit Grep Glob
compatibility: Requires Python 3.6+. If Python is not installed, install via uv (https://docs.astral.sh/uv/). No network calls, no API access, no authentication needed.
metadata:
  version: 0.1.0
  author: power-automate-package-editor
---

# Power Automate Flow Editor (zip interchange, no API)

## What this skill does

Author, inspect, validate, extract, edit, and repackage Power Automate cloud flow **`.zip` packages** — the "Package (.zip)" / legacy import format used by `make.powerautomate.com`. No Microsoft Graph API, no Dataverse Web API, no `az login`, no OAuth tokens, no network calls to Power Platform. The user imports the produced `.zip` through the portal UI manually.

## When to use

- User wants to **create** a new flow definition and get an import-ready `.zip`
- User has an **exported** flow `.zip` and wants to inspect, validate, or edit it
- User needs to **migrate** environment references (SharePoint URLs, list names, tenant strings) between tenants
- User wants to **edit the WDL definition** (triggers, actions, expressions) inside an exported package

## When NOT to use

- User wants to **deploy, activate, enable, or disable** a flow live → this skill cannot do that; it only produces `.zip` files for manual portal import
- User wants to **authenticate** with a Power Platform tenant → refused; no auth flows
- User has a **solution-scoped** export (contains `solution.xml`) → declined; out of scope. Use a solution-aware tool or re-export as "Package (.zip)"
- User wants to manage **desktop flows (RPA)** → out of scope

## Workflow selection

| Intent | Workflow | Commands |
|--------|----------|----------|
| Create a new flow | **Create** | `flowkit.py new <name>`, then edit the definition |
| Understand what's in a zip | **Inspect** | `flowkit.py inspect <zip>` |
| Check a zip before importing | **Validate** | `flowkit.py validate <zip>` |
| Edit the definition manually | **Extract → Edit → Repack** | `flowkit.py extract`, edit JSON, `flowkit.py repack` |
| Migrate environment references | **Replace** | `flowkit.py replace <zip> --find ... --replace ...` |

## The CLI: `scripts/flowkit.py`

All operations go through this single script. Run `python3 scripts/flowkit.py help` for usage.

### Commands

```
new <displayName> [--out <dir>]          Scaffold a new flow package as a .zip
inspect <zip>                            Print a readable summary of the flow
validate <zip>                           Validate package structure (silent on success)
extract <zip> [--out <dir>]              Extract zip to a directory for editing
repack <dir> [--out <zip>]               Repack an extracted directory into a .zip
replace <zip> --find <str> --replace <str> [--out <zip>]
                                         Literal string replace across all JSON files
help                                     Print usage
```

All commands exit 0 on success, non-zero on failure with a stderr error. No network. No auth.

## Creating a new flow

1. Run `python3 scripts/flowkit.py new "My Flow Name" --out ./out/` to scaffold the package skeleton.
2. The produced `.zip` contains a minimal valid definition with a `Manual` (HTTP request) trigger and no actions.
3. **Edit the definition** to match the user's intent: change the trigger type, add actions, wire connection references. See [references/wdl-action-recipes.md](references/wdl-action-recipes.md) for the WDL schema and common action/trigger recipes (SharePoint, Outlook, Teams, Dataverse, HTTP).
4. After editing, `validate` the zip, then tell the user to import via: **Power Automate > My Flows > Import > Import Package (Legacy)**.

## Editing an existing flow

1. `extract` the zip to a directory.
2. Tell the user which files are safe to edit vs. which to leave alone (see table below).
3. After editing, `repack` the directory into a new `.zip`.

### What's safe to edit

| File | Safe to edit | Leave alone |
|------|-------------|------------|
| `definition.json` | `triggers`, `actions`, `parameters`, expressions | — |
| `connections.json` | `dataSources` (environment URLs) | `connectionName`, `id` |
| `manifest.json` | `details.displayName`, `details.description` | GUIDs, resource IDs, `dependsOn` |
| `flow.json` (if present) | `displayName` | `state`, `definitionSummary` |
| Folder names under `Microsoft.Flow/flows/` | — | Flow UUIDs (used as resource keys) |

## Migrating environment references

Use `replace` for tenant-to-tenant migrations (e.g., SharePoint site URLs, list names, email domains):

```
python3 scripts/flowkit.py replace ./MyFlow.zip \
  --find "https://oldtenant.sharepoint.com/sites/OldSite" \
  --replace "https://newtenant.sharepoint.com/sites/NewSite" \
  --out ./MyFlow-migrated.zip
```

The command does literal string replacement across all `.json` files in the package, validates the result, and repacks. It never touches GUIDs or resource IDs — only the literal string matches. The original zip is never modified.

## Package structure

The skill handles two structural variants of the non-solution import format. See [references/package-structure.md](references/package-structure.md) for the full layout, field-by-field reference, and how to detect which variant an input uses.

## Important constraints

- **No API access.** This skill never calls Microsoft Graph, Dataverse, Power Platform, or Power Automate management APIs. It cannot deploy, activate, or read live flows.
- **No authentication.** It never attempts `az login`, Entra auth, or any OAuth flow. It refuses if asked.
- **Solution zips are out of scope.** If a zip contains `solution.xml`, the skill detects it and declines with guidance to re-export as "Package (.zip)".
- **Original zips are never mutated.** All operations work on temp copies or write new output files.
- **Connections are remapped on import.** The exported package does not include the connections themselves, only references. The user recreates connections during the portal import wizard.

## References

- [references/package-structure.md](references/package-structure.md) — Full zip layout, both variants, field-by-field reference
- [references/wdl-action-recipes.md](references/wdl-action-recipes.md) — Workflow Definition Language schema, trigger/action types, common connector recipes
- [references/import-procedure.md](references/import-procedure.md) — Step-by-step portal import procedure to give the user after producing a zip