# Portal Import Procedure

After the skill produces a `.zip`, the user imports it through the Power Automate portal. Give them these steps.

## Import steps

1. Go to [make.powerautomate.com](https://make.powerautomate.com) and sign in with your Microsoft 365 or organizational account.
2. In the left navigation pane, select **My flows** > **Cloud flows**.
3. On the top menu, select **Import** > **Import Package (Legacy)**.
4. Select **Upload**, browse to the `.zip` file the skill produced, and select **Open**.
5. Wait for the upload to complete — the package details appear.
6. In the **IMPORT SETUP** column, select the content in the first row, then choose:
   - **Create as New** — to create a new flow from the package
   - **Update** — to update an existing flow (if the flow already exists in this environment)
7. For each connection reference, select the action icon and choose or create the appropriate connection:
   - **SharePoint** — select the SharePoint site connection
   - **Office 365 Outlook** — select your Outlook connection
   - **Teams** — select your Teams connection
   - **Dataverse** — usually auto-resolves
8. Select **Save** / **Import** at the bottom.
9. After import succeeds, the flow appears under **My flows**.
10. Select the flow name to open it, then select **Test** to run a manual or automatic test.

## Common import failures

| Error | Cause | Fix |
|-------|-------|-----|
| "Something went wrong" | Invalid zip structure or corrupt JSON | Run `flowkit.py validate <zip>` before importing |
| Connection mapping required | `connections.json` absent or connection not found | Create the connection in the target environment first, then re-import |
| "Resource not found" | Flow GUID references a deleted resource | Re-export the flow and start fresh |
| Schema mismatch | Target list/site has different internal field names | Edit `definition.json` to match target field names before importing |

## After import

- Connections are never included in the export — only references. The user recreates them during import.
- If the flow was exported as **Started** (on), it imports as **Stopped** (off) by default. The user turns it on manually after verifying connections.
- Environment-specific values (SharePoint URLs, list names, email addresses) may need adjustment — use `flowkit.py replace` before importing, or edit `definition.json` after extracting.