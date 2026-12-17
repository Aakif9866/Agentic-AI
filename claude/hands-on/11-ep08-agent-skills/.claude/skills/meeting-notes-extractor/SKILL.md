---
name: meeting-notes-extractor
description: Extracts action items, owners, deadlines and decisions from raw meeting notes into actions.json. Use when the user provides meeting notes, a transcript, or asks to pull action items from a meeting.
---

# Meeting notes extractor

## Input
A plain-text meeting notes file (e.g. `meeting.txt`).

## Output
Write `actions.json` in the working directory with exactly this shape:

```json
{
  "meeting_title": "string",
  "date": "YYYY-MM-DD or null",
  "decisions": ["string"],
  "action_items": [
    {"task": "string", "owner": "string or null", "deadline": "YYYY-MM-DD or null", "priority": "high|medium|low"}
  ]
}
```

## Steps
<!-- TODO: refine these while watching the video -->
1. Read the notes file.
2. Identify every concrete commitment ("X will do Y by Z") as an action item.
3. Never invent owners or dates — use null when absent.
4. Write `actions.json` and reply with a one-line summary (count of items).
