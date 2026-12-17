---
name: release-notes
description: Write release notes from git history. Use when the user asks for release notes, a changelog, or "what changed since the last release".
---
# Release notes

1. Find the last tag: `git describe --tags --abbrev=0` (if none, use the first commit).
2. List changes: `git log --oneline <last-tag>..HEAD`.
3. Group them under **Features**, **Fixes**, **Chores**. Drop merge commits.
4. Write one plain-English line per item, user-facing wording, no commit hashes.
5. Put the result at the top of `CHANGELOG.md` under today's date.
