---
name: memory-location
description: This project stores memory locally in .claude/memory, not the global Claude memory folder
metadata:
  type: feedback
---

For this project (OpenSkill-SpeedCubing), write and read memory files from this
repo's own `.claude/memory/` folder (index at `.claude/MEMORY.md`) — do not use the
global `~/.claude/projects/.../memory/` store for this project's memory, unless
something is genuinely important enough to warrant global visibility across all
projects.

**Why:** User explicitly asked (2026-07-15) to keep this project's memory
self-contained in the repo rather than mixed into the global memory store used
across all projects.

**How to apply:** Before saving any new memory in a future session on this project,
write the file under `.claude/memory/` and add its index line to `.claude/MEMORY.md`.
Note: unlike the global memory folder, this local one is not guaranteed to be
auto-loaded into context by the harness at session start — `CLAUDE.md` (which *is*
always loaded) should carry a pointer to check `.claude/MEMORY.md` if durable
context needs to survive reliably.
