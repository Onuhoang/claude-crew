# chat-status

A Claude Code desktop mod that draws a short band above the prompt in every chat:

```
⚠ 1 needs you: UGC
● 2 working: Job: video A  ·  Scheduler
✓ Finished: Personal brand (4m ago)  ·  Mods workshop (12m ago)
```

- **needs you**: chats the desktop app marks as waiting on you (a question, a plan or card to approve, a permission prompt), longest-waiting first.
- **working**: chats running a turn right now.
- **Finished**: chats that went idle in the last 30 minutes (up to four).

It reads the app's own session list (`ccd_session_mgmt` / `list_sessions`) every 20 seconds and after each turn, so it shows the same state as the sidebar and can't go stale. With nothing to show it draws nothing. Headless runs (`claude -p` from scripts) skip it when `HEADMASTER_HEADLESS` is set.

**Install:** add this folder's full path to `CLAUDE_CODE_PLUGIN_DIRS` in the `env` block of `~/.claude/settings.json` (see the main README). **Test:** `claude plugin test mods/chat-status`.

`tsconfig.json` extends the type files Claude Code writes beside the mod (`.claude-plugin/types/`) the first time it loads it; they are git-ignored.
