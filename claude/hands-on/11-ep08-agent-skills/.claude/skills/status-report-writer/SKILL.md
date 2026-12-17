---
name: status-report-writer
description: Turns actions.json (produced by meeting-notes-extractor) into a formatted markdown status report, report.md, grouped by owner and sorted by deadline. Use when the user asks for a status report or summary from extracted action items.
---

# Status report writer

## Input
`actions.json` in the working directory (schema defined by the `meeting-notes-extractor` skill).

## Output
`report.md` with:
1. Title + date
2. **Decisions** — bullet list
3. **Action items by owner** — a table per owner: Task | Deadline | Priority (sorted by deadline, nulls last)
4. **Unassigned** — items with no owner
5. **Risks** — high-priority items due within 7 days

## Steps
<!-- TODO: refine these while watching the video -->
1. Read `actions.json`. If missing, tell the user to run the extractor first.
2. Build the report exactly in the order above.
3. Write `report.md` and reply with its path.
