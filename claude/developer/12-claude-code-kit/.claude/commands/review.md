---
description: Review the current git diff for bugs and risky changes
---
Review the uncommitted changes (`git diff`) $ARGUMENTS

Report, as a numbered list with file:line:
1. Bugs or crashes
2. Security problems (secrets, injection, unsafe input)
3. Missing tests

Skip style nitpicks. If nothing is wrong, say "Looks good" in one line.
