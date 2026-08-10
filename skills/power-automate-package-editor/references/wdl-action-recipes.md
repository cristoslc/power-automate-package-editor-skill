# Workflow Definition Language (WDL) — Trigger & Action Recipes

The flow logic lives in `definition.json` under `triggers` and `actions`. The schema is the Azure Logic Apps Workflow Definition Language:

```
https://schema.management.azure.com/providers/Microsoft.Logic/schemas/2016-06-01/workflowdefinition.json#
```

## Structure

```json
{
  "$schema": "https://schema.management.azure.com/providers/Microsoft.Logic/schemas/2016-06-01/workflowdefinition.json#",
  "contentVersion": "1.0.0.0",
  "triggers": {
    "<TriggerName>": { "type": "...", "inputs": { ... } }
  },
  "actions": {
    "<ActionName>": { "type": "...", "inputs": { ... }, "runAfter": {} }
  }
}
```

Action ordering is controlled by `runAfter`, not by position in the JSON. The first action runs after the trigger; subsequent actions list their predecessor in `runAfter`.

## Common trigger types

### Manual (instant button)

```json
"Manual": {
  "type": "Request",
  "kind": "Http",
  "inputs": {
    "schema": { "type": "object", "properties": {} }
  }
}
```

### Recurrence (scheduled)

```json
"Recurrence": {
  "type": "Recurrence",
  "recurrence": { "frequency": "Week", "interval": 1, "startTime": "2025-01-15T09:00:00Z" }
}
```

### SharePoint — When an item is created

```json
"When_an_item_is_created": {
  "type": "OpenApiConnectionWebhook",
  "inputs": {
    "host": {
      "connectionName": "shared_sharepointonline",
      "apiId": "/providers/Microsoft.PowerApps/apis/shared_sharepointonline",
      "operationId": "GetOnNewItems"
    },
    "parameters": {
      "dataset": "https://tenant.sharepoint.com/sites/MySite",
      "table": "MyList"
    }
  }
}
```

### Dataverse — When a row is added

```json
"When_a_row_is_added": {
  "type": "OpenApiConnectionWebhook",
  "inputs": {
    "host": {
      "connectionName": "shared_commondataserviceforapps",
      "apiId": "/providers/Microsoft.PowerApps/apis/shared_commondataserviceforapps",
      "operationId": "SubscribeWebhookTrigger"
    },
    "parameters": {
      "subscriptionRequest/message": 1,
      "subscriptionRequest/entityname": "contoso_asset",
      "subscriptionRequest/scope": 4
    }
  }
}
```

## Common action types

### Send an email (Office 365 Outlook)

```json
"Send_an_email": {
  "type": "OpenApiConnection",
  "inputs": {
    "host": {
      "connectionName": "shared_office365",
      "apiId": "/providers/Microsoft.PowerApps/apis/shared_office365",
      "operationId": "SendEmailV2"
    },
    "parameters": {
      "to": "user@example.com",
      "subject": "New item created",
      "body": "Item: @{triggerOutputs()?['body/Title']}"
    }
  },
  "runAfter": {}
}
```

### Create item (SharePoint)

```json
"Create_item": {
  "type": "OpenApiConnection",
  "inputs": {
    "host": {
      "connectionName": "shared_sharepointonline",
      "apiId": "/providers/Microsoft.PowerApps/apis/shared_sharepointonline",
      "operationId": "CreateItem"
    },
    "parameters": {
      "dataset": "https://tenant.sharepoint.com/sites/MySite",
      "table": "TargetList",
      "item": {
        "Title": "@{triggerOutputs()?['body/Title']}",
        "Description": "@{triggerOutputs()?['body/Description']}"
      }
    }
  },
  "runAfter": {}
}
```

### HTTP request

```json
"HTTP": {
  "type": "Http",
  "inputs": {
    "method": "GET",
    "uri": "https://api.example.com/data",
    "headers": { "Accept": "application/json" }
  },
  "runAfter": {},
  "metadata": {}
}
```

### Compose (data operation)

```json
"Compose": {
  "type": "Compose",
  "inputs": "@concat(triggerOutputs()?['body/FirstName'], ' ', triggerOutputs()?['body/LastName'])",
  "runAfter": {}
}
```

### Condition (if/else)

```json
"Condition": {
  "type": "If",
  "expression": {
    "equals": ["@triggerOutputs()?['body/Status']", "Approved"]
  },
  "actions": {
    "Send_approval_email": { "type": "OpenApiConnection", "inputs": { ... }, "runAfter": {} }
  },
  "else": {
    "actions": {
      "Send_rejection_email": { "type": "OpenApiConnection", "inputs": { ... }, "runAfter": {} }
    }
  },
  "runAfter": {}
}
```

### Apply to each (loop)

```json
"Apply_to_each": {
  "type": "Foreach",
  "foreach": "@triggerOutputs()?['body/items']",
  "actions": {
    "Process_item": { "type": "Compose", "inputs": "@item()", "runAfter": {} }
  },
  "runAfter": {},
  "metadata": {}
}
```

## Connection references

When using connectors (SharePoint, Outlook, Teams, etc.), wire connection references in the `properties.connectionReferences` block of the wrapped definition form:

```json
"connectionReferences": {
  "shared_sharepointonline": {
    "runtimeSource": "embedded",
    "connection": {},
    "api": { "name": "shared_sharepointonline" }
  },
  "shared_office365": {
    "runtimeSource": "embedded",
    "connection": {},
    "api": { "name": "shared_office365" }
  }
}
```

For the embedded Dataverse connector (`shared_commondataserviceforapps`), an empty `connection` object auto-resolves on import. For OAuth-based connectors (Office 365, SharePoint, Teams), the user remaps connections during the portal import wizard — leave `connection` empty and the portal will prompt.

## Expression syntax

WDL expressions use the `@{...}` interpolation form inside string values, or `@...` as a standalone value:

- `@triggerOutputs()?['body/Title']` — null-safe access to trigger output
- `@concat(a, b)` — string concatenation
- `@equals(outputs('Action1')?['body/status'], 'ok')` — comparison
- `@item()` — current item in a Foreach loop
- `@length(array)` — array length

Always use the null-safe access operator `?[]` and `?.` to avoid runtime failures on missing fields.

## Key rules

1. **Name every action** descriptively — action names are the flow's documentation
2. **Add `description`** to every trigger and action for maintainability
3. **Set `runAfter`** explicitly — don't rely on JSON ordering
4. **Use null-safe access** (`?[]`, `?.`) in all expressions
5. **Connection references** go in `properties.connectionReferences` (wrapped form) or top-level (flat form) — the portal resolves them on import