# 11 — Ep 08: Claude Agent Skills — Build & Chain Two Real Skills

Type: **build** · Package: `claude-agent-sdk` · Run: `uv run python 11-ep08-agent-skills/starter.py`

## Goal
Write two Skills from scratch and have an agent chain them: **skill 1** turns raw meeting notes into structured
JSON, **skill 2** turns that JSON into a formatted status report.

## Concepts
- **Skill** = a folder with `SKILL.md` + optional scripts/templates/reference files.
  ```markdown
  ---
  name: meeting-notes-extractor
  description: Extracts action items, owners and deadlines from raw meeting notes into JSON. Use when the user provides meeting notes or transcripts.
  ---
  # Instructions ...
  ```
- **Progressive disclosure:** at startup only `name` + `description` sit in context (cheap). The body loads when
  the skill is triggered; extra files load only if the body references them. → you can install many skills.
- **The description is the trigger.** Say *what* it does and *when* to use it.
- **Locations:** project `.claude/skills/<name>/SKILL.md`, user `~/.claude/skills/<name>/SKILL.md`, plugins.
- **SDK usage:** `setting_sources=["project"]` (loads `.claude/` from `cwd`) + allow the `"Skill"` tool
  (+ whatever tools the skill needs, e.g. `Read`, `Write`, `Bash`).
- **API usage:** `container={"skills": [...]}` + code execution tool — Anthropic prebuilt skills (pptx, xlsx, docx, pdf) or uploaded custom skills (`client.skills.*`).
- **Skills vs tools vs subagents vs CLAUDE.md:** Skills = on-demand know-how/procedures; tools = actions;
  subagents = separate context; CLAUDE.md = always-loaded project rules.
- **Chaining:** skill A writes a file → skill B reads it. Keep the interface (file name + format) explicit in both.

## Build steps
- [ ] 1. Read the two skeleton `SKILL.md` files in `.claude/skills/` and complete their instructions.
- [ ] 2. Run the starter: agent should trigger skill 1 on `meeting.txt` → `actions.json`.
- [ ] 3. Then trigger skill 2 → `report.md`.
- [ ] 4. Check the init message lists your skills; log `Skill` tool uses.
- [ ] 5. Add a helper script to skill 2 (e.g. `scripts/format_dates.py`) referenced from SKILL.md.
- [ ] 6. Tweak a description so it *doesn't* trigger — learn how sensitive triggering is.

## Exercises
1. Add a third skill "email-drafter" chained after the report.
2. Move one skill to `~/.claude/skills/` and use `setting_sources=["user", "project"]`.
3. Try the API route with a prebuilt `xlsx` skill (needs code execution).

## Exam check
- What is progressive disclosure and why does it matter?
- Which frontmatter field controls when a skill is used?
- What two settings does the Agent SDK need to use project skills?

## My notes
