---
description: RULES.md auto-injection for app.balancia — pre-edit hook loads folder RULES.md before Edit/Write
paths:
  - "app.balancia/**/*.vue"
  - "app.balancia/**/*.ts"
---
# RULES.md Auto-Injection

Before every **Edit** or **Write** on Vue/TS files under `app.balancia/src/`, a pre-edit hook injects the full `RULES.md` chain from the target file's folder up to `app.balancia/src/`.

**Closer `RULES.md` files override parent rules.** Files outside `app.balancia/src/` are ignored.

## Hook locations

| Tool | Hook |
| --- | --- |
| Claude Code | `.claude/hooks/pre-edit-rules.sh` → `cortex/hooks/inject-rules-context.py` |

The Cursor hook (`.cursor/hooks/pre-edit-rules.sh`) and the folder rules in `.cursor/rules/celer-folder-*.mdc` are gone since Cursor was retired on 2026-12-02 (balancia-6): the owner no longer uses it, and the `.cursor/` mirror made every rule and command change twice.

## Agent obligations

1. **Follow injected RULES.md content** — it takes priority over generic conventions when they conflict.
2. On **Read** or planning (no Edit/Write yet), manually read `RULES.md` in the folder chain if not already injected.
