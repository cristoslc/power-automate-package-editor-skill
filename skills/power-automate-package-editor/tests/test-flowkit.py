#!/usr/bin/env python3
"""test-flowkit.py — Acceptance tests for scripts/flowkit.py

Covers all subcommands: new, inspect, validate, extract, repack, replace, help.
Uses a temp workspace; cleans up on exit.
"""

import json
import os
import shutil
import subprocess
import sys
import tempfile
import zipfile

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
TARGET = os.path.join(os.path.dirname(SCRIPT_DIR), "scripts", "flowkit.py")

WDL_SCHEMA_REF = "https://schema.management.azure.com/providers/Microsoft.Logic/schemas/2016-06-01/workflowdefinition.json#"

PASS = 0
FAIL = 0


def pass_(msg):
    global PASS
    print(f"  PASS: {msg}")
    PASS += 1


def fail(msg, detail=""):
    global FAIL
    print(f"  FAIL: {msg} - {detail}")
    FAIL += 1


def run(*args):
    """Run flowkit.py with args, return (returncode, stdout+stderr)."""
    result = subprocess.run(
        [sys.executable, TARGET] + list(args),
        capture_output=True, text=True
    )
    output = result.stdout + result.stderr
    return result.returncode, output


WORK = tempfile.mkdtemp()


def cleanup():
    shutil.rmtree(WORK, ignore_errors=True)


atexit = False
try:
    import atexit
    atexit.register(cleanup)
except ImportError:
    pass


print("=== flowkit.py Acceptance Tests ===")
print(f"Script: {TARGET}")
print(f"Workspace: {WORK}")
print("")

# ============================================================================
# AC1: help subcommand prints usage and exits 0
# ============================================================================
rc, output = run("help")
if rc == 0:
    pass_("AC1: help exits 0")
else:
    fail("AC1: exit code", f"expected 0, got {rc}")

if "usage" in output.lower() or "flowkit" in output.lower():
    pass_("AC1: help output mentions usage or flowkit")
else:
    fail("AC1: help output", f"no usage text in output={output}")

# ============================================================================
# AC2: no args prints usage to stderr and exits non-zero
# ============================================================================
rc, output = run()
if rc != 0:
    pass_("AC2: no args exits non-zero")
else:
    fail("AC2: exit code", "expected non-zero, got 0")

if "usage" in output.lower() or "error" in output.lower() or "required" in output.lower():
    pass_("AC2: no args prints usage/error")
else:
    fail("AC2: no args output", f"no usage/error in output={output}")

# ============================================================================
# AC3: new creates a valid zip with manifest.json and definition.json
# ============================================================================
new_out = os.path.join(WORK, "new")
rc, output = run("new", "TestFlow", "--out", new_out)
if rc == 0:
    pass_("AC3: new exits 0")
else:
    fail("AC3: exit code", f"expected 0, got {rc}")

NEW_ZIP = os.path.join(new_out, "TestFlow.zip")
if os.path.isfile(NEW_ZIP):
    pass_("AC3: new produced a .zip file")
else:
    fail("AC3: zip file", f"not found at {NEW_ZIP}")

NEW_EXTRACT = os.path.join(WORK, "new-extracted")
os.makedirs(NEW_EXTRACT, exist_ok=True)
try:
    with zipfile.ZipFile(NEW_ZIP, "r") as zf:
        zf.extractall(NEW_EXTRACT)
    pass_("AC3: new zip is a valid archive")
except Exception:
    fail("AC3: zip archive", "unzip failed")

if os.path.isfile(os.path.join(NEW_EXTRACT, "manifest.json")):
    pass_("AC3: manifest.json present at root")
else:
    fail("AC3: manifest.json", "not found at zip root")

def_found = None
for dirpath, _d, filenames in os.walk(NEW_EXTRACT):
    if "definition.json" in filenames:
        def_found = os.path.join(dirpath, "definition.json")
        break
if def_found:
    pass_("AC3: definition.json present in package")
else:
    fail("AC3: definition.json", "not found anywhere in zip")

# ============================================================================
# AC4: validate on the new zip exits 0 (it's valid by construction)
# ============================================================================
rc, output = run("validate", NEW_ZIP)
if rc == 0:
    pass_("AC4: validate exits 0 on valid zip")
else:
    fail("AC4: exit code", f"expected 0, got {rc} - output={output}")

# ============================================================================
# AC5: inspect on the new zip prints summary with display name and trigger
# ============================================================================
rc, output = run("inspect", NEW_ZIP)
if rc == 0:
    pass_("AC5: inspect exits 0 on valid zip")
else:
    fail("AC5: exit code", f"expected 0, got {rc} - output={output}")

if "TestFlow" in output:
    pass_("AC5: inspect shows display name")
else:
    fail("AC5: display name", f"TestFlow not in output={output}")

if "trigger" in output.lower():
    pass_("AC5: inspect mentions trigger")
else:
    fail("AC5: trigger", f"no trigger mention in output={output}")

# ============================================================================
# AC6: validate on a non-zip file exits non-zero with error
# ============================================================================
notazip = os.path.join(WORK, "notazip.zip")
with open(notazip, "w") as f:
    f.write("not a zip")
rc, output = run("validate", notazip)
if rc != 0:
    pass_("AC6: validate exits non-zero on non-zip")
else:
    fail("AC6: exit code", "expected non-zero, got 0")

if "error" in output.lower() or "invalid" in output.lower() or "not a valid" in output.lower():
    pass_("AC6: validate prints error for non-zip")
else:
    fail("AC6: error message", f"no error text in output={output}")

# ============================================================================
# AC7: validate on a zip missing manifest.json exits non-zero
# ============================================================================
BAD_DIR = os.path.join(WORK, "bad-dir")
os.makedirs(os.path.join(BAD_DIR, "Microsoft.Flow", "flows", "test-guid"), exist_ok=True)
with open(os.path.join(BAD_DIR, "Microsoft.Flow", "flows", "test-guid", "definition.json"), "w") as f:
    json.dump({"$schema": WDL_SCHEMA_REF, "triggers": {}, "actions": {}}, f)
BAD_ZIP = os.path.join(WORK, "bad.zip")
with zipfile.ZipFile(BAD_ZIP, "w", zipfile.ZIP_DEFLATED) as zf:
    for dirpath, _d, filenames in os.walk(BAD_DIR):
        for fn in filenames:
            fp = os.path.join(dirpath, fn)
            zf.write(fp, os.path.relpath(fp, BAD_DIR))
rc, output = run("validate", BAD_ZIP)
if rc != 0:
    pass_("AC7: validate exits non-zero when manifest.json missing")
else:
    fail("AC7: exit code", "expected non-zero, got 0")

if "manifest" in output.lower():
    pass_("AC7: error mentions manifest")
else:
    fail("AC7: error text", f"no manifest mention in output={output}")

# ============================================================================
# AC8: extract writes files to output dir and leaves original untouched
# ============================================================================
EXTRACT_OUT = os.path.join(WORK, "extracted")
rc, output = run("extract", NEW_ZIP, "--out", EXTRACT_OUT)
if rc == 0:
    pass_("AC8: extract exits 0")
else:
    fail("AC8: exit code", f"expected 0, got {rc} - output={output}")

if os.path.isfile(os.path.join(EXTRACT_OUT, "manifest.json")):
    pass_("AC8: extract wrote manifest.json to output dir")
else:
    fail("AC8: extracted manifest", f"not found at {EXTRACT_OUT}/manifest.json")

if os.path.isfile(NEW_ZIP):
    pass_("AC8: original zip still exists")
else:
    fail("AC8: original zip", "missing after extract")

# ============================================================================
# AC9: repack on an extracted directory produces a valid zip
# ============================================================================
REPACK_ZIP = os.path.join(WORK, "repacked.zip")
rc, output = run("repack", EXTRACT_OUT, "--out", REPACK_ZIP)
if rc == 0:
    pass_("AC9: repack exits 0")
else:
    fail("AC9: exit code", f"expected 0, got {rc} - output={output}")

if os.path.isfile(REPACK_ZIP):
    pass_("AC9: repack produced a .zip")
else:
    fail("AC9: repack zip", f"not found at {REPACK_ZIP}")

rc, output = run("validate", REPACK_ZIP)
if rc == 0:
    pass_("AC9: repacked zip is valid")
else:
    fail("AC9: repack validation", f"repacked zip failed validation - output={output}")

# ============================================================================
# AC10: repack refuses a directory with invalid definition.json
# ============================================================================
BAD_DEF_DIR = os.path.join(WORK, "bad-def")
os.makedirs(os.path.join(BAD_DEF_DIR, "Microsoft.Flow", "flows", "test-guid"), exist_ok=True)
with open(os.path.join(BAD_DEF_DIR, "manifest.json"), "w") as f:
    json.dump({"valid": "json", "manifest": "yes"}, f)
with open(os.path.join(BAD_DEF_DIR, "Microsoft.Flow", "flows", "test-guid", "definition.json"), "w") as f:
    f.write("{ this is not valid json }")
rc, output = run("repack", BAD_DEF_DIR, "--out", os.path.join(WORK, "baddef.zip"))
if rc != 0:
    pass_("AC10: repack exits non-zero on invalid definition.json")
else:
    fail("AC10: exit code", "expected non-zero, got 0")

if any(w in output.lower() for w in ["invalid", "json", "definition"]):
    pass_("AC10: error mentions JSON/definition")
else:
    fail("AC10: error text", f"no json/definition mention in output={output}")

# ============================================================================
# AC11: repack refuses a directory missing definition.json entirely
# ============================================================================
NO_DEF_DIR = os.path.join(WORK, "no-def")
os.makedirs(os.path.join(NO_DEF_DIR, "Microsoft.Flow", "flows", "test-guid"), exist_ok=True)
with open(os.path.join(NO_DEF_DIR, "manifest.json"), "w") as f:
    json.dump({"schema": "1.0", "details": {"displayName": "test"}}, f)
rc, output = run("repack", NO_DEF_DIR, "--out", os.path.join(WORK, "nodef.zip"))
if rc != 0:
    pass_("AC11: repack exits non-zero when definition.json missing")
else:
    fail("AC11: exit code", "expected non-zero, got 0")

# ============================================================================
# AC12: replace does string substitution and produces a new valid zip
# ============================================================================
REPLACE_DIR = os.path.join(WORK, "replace-src")
os.makedirs(os.path.join(REPLACE_DIR, "Microsoft.Flow", "flows", "replace-guid"), exist_ok=True)
with open(os.path.join(REPLACE_DIR, "manifest.json"), "w") as f:
    json.dump({"schema": "1.0", "details": {"displayName": "ReplaceTest", "description": "test flow"}, "resources": {}}, f)
with open(os.path.join(REPLACE_DIR, "Microsoft.Flow", "flows", "replace-guid", "definition.json"), "w") as f:
    json.dump({
        "$schema": WDL_SCHEMA_REF,
        "triggers": {"When_item_created": {"type": "OpenApiConnectionWebhook", "inputs": {"host": {"connectionName": "shared_sharepointonline", "apiId": "/providers/Microsoft.PowerApps/apis/shared_sharepointonline"}, "parameters": {"dataset": "https://oldtenant.sharepoint.com/sites/OldSite", "table": "MyList"}}}},
        "actions": {}
    }, f)
REPLACE_SRC_ZIP = os.path.join(WORK, "replace-src.zip")
with zipfile.ZipFile(REPLACE_SRC_ZIP, "w", zipfile.ZIP_DEFLATED) as zf:
    for dirpath, _d, filenames in os.walk(REPLACE_DIR):
        for fn in filenames:
            fp = os.path.join(dirpath, fn)
            zf.write(fp, os.path.relpath(fp, REPLACE_DIR))
REPLACE_OUT_ZIP = os.path.join(WORK, "replace-out.zip")
rc, output = run("replace", REPLACE_SRC_ZIP, "--find", "https://oldtenant.sharepoint.com/sites/OldSite", "--replace", "https://newtenant.sharepoint.com/sites/NewSite", "--out", REPLACE_OUT_ZIP)
if rc == 0:
    pass_("AC12: replace exits 0")
else:
    fail("AC12: exit code", f"expected 0, got {rc} - output={output}")

if os.path.isfile(REPLACE_OUT_ZIP):
    pass_("AC12: replace produced output zip")
else:
    fail("AC12: output zip", f"not found at {REPLACE_OUT_ZIP}")

REPLACE_CHECK = os.path.join(WORK, "replace-check")
os.makedirs(REPLACE_CHECK, exist_ok=True)
with zipfile.ZipFile(REPLACE_OUT_ZIP, "r") as zf:
    zf.extractall(REPLACE_CHECK)
with open(os.path.join(REPLACE_CHECK, "Microsoft.Flow", "flows", "replace-guid", "definition.json"), "r") as f:
    def_content = f.read()
if "newtenant.sharepoint.com/sites/NewSite" in def_content:
    pass_("AC12: replacement text present in output")
else:
    fail("AC12: replacement", "new URL not found in definition.json")

if "oldtenant.sharepoint.com" not in def_content:
    pass_("AC12: old text removed from output")
else:
    fail("AC12: old text remains", "old URL still in definition.json")

ORIG_CHECK = os.path.join(WORK, "orig-check")
os.makedirs(ORIG_CHECK, exist_ok=True)
with zipfile.ZipFile(REPLACE_SRC_ZIP, "r") as zf:
    zf.extractall(ORIG_CHECK)
with open(os.path.join(ORIG_CHECK, "Microsoft.Flow", "flows", "replace-guid", "definition.json"), "r") as f:
    orig_def = f.read()
if "oldtenant.sharepoint.com" in orig_def:
    pass_("AC12: original zip unchanged")
else:
    fail("AC12: original mutated", "original zip was modified in place")

# ============================================================================
# AC13: replace on a zip with no matches exits 0 but reports zero replacements
# ============================================================================
rc, output = run("replace", NEW_ZIP, "--find", "NONEXISTENT_STRING_XYZ", "--replace", "anything", "--out", os.path.join(WORK, "noop.zip"))
if rc == 0:
    pass_("AC13: replace exits 0 when no matches found")
else:
    fail("AC13: exit code", f"expected 0, got {rc} - output={output}")

if "0 replacement" in output.lower() or "no match" in output.lower() or "0 match" in output.lower():
    pass_("AC13: replace reports zero replacements")
else:
    fail("AC13: zero report", f"no zero-replacement message in output={output}")

# ============================================================================
# AC14: inspect on a solution-scoped zip (contains solution.xml) detects and warns
# ============================================================================
SOL_DIR = os.path.join(WORK, "solution-dir")
os.makedirs(os.path.join(SOL_DIR, "Workflows"), exist_ok=True)
with open(os.path.join(SOL_DIR, "solution.xml"), "w") as f:
    f.write("<Solution><Manifest>test</Manifest></Solution>")
with open(os.path.join(SOL_DIR, "Workflows", "myflow.json"), "w") as f:
    json.dump({"definition": {}}, f)
SOL_ZIP = os.path.join(WORK, "solution.zip")
with zipfile.ZipFile(SOL_ZIP, "w", zipfile.ZIP_DEFLATED) as zf:
    for dirpath, _d, filenames in os.walk(SOL_DIR):
        for fn in filenames:
            fp = os.path.join(dirpath, fn)
            zf.write(fp, os.path.relpath(fp, SOL_DIR))
rc, output = run("inspect", SOL_ZIP)
if rc != 0:
    pass_("AC14: inspect exits non-zero on solution zip")
else:
    fail("AC14: exit code", "expected non-zero for solution zip, got 0")

if "solution" in output.lower():
    pass_("AC14: inspect mentions solution in error")
else:
    fail("AC14: solution mention", f"no 'solution' in output={output}")

# ============================================================================
# AC15: new with missing display name exits non-zero
# ============================================================================
rc, output = run("new")
if rc != 0:
    pass_("AC15: new exits non-zero without display name")
else:
    fail("AC15: exit code", "expected non-zero, got 0")

if any(w in output.lower() for w in ["error", "required", "usage", "name"]):
    pass_("AC15: new prints error about missing name")
else:
    fail("AC15: error text", f"no error/usage in output={output}")

print("")
print(f"=== Results: {PASS} passed, {FAIL} failed ===")
sys.exit(0 if FAIL == 0 else 1)