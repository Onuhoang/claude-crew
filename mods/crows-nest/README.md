# crows-nest (the status band)

The lookout up the mast: a Claude Code desktop mod that draws a short band above the prompt in every chat, so you can see the whole crew from wherever you are:

```
⚠ 1 needs you: UGC lead
● 2 working: Deckhand: video A  ·  Purser
✓ Finished: Personal brand lead (4m ago)  ·  Carpenter (12m ago)
```

- **needs you**: chats the desktop app marks as waiting on you (a question, a plan or card to approve, a permission prompt), longest-waiting first.
- **working**: chats running a turn right now.
- **Finished**: chats that went idle in the last 30 minutes (up to four).

It reads the app's own session list (`ccd_session_mgmt` / `list_sessions`) every 20 seconds and after each turn, so it shows the same state as the sidebar and can't go stale. With nothing to show it draws nothing. Headless runs (`claude -p` from scripts) skip it when `CREW_HEADLESS` is set.

**Install:** add this folder's full path to `CLAUDE_CODE_PLUGIN_DIRS` in the `env` block of `~/.claude/settings.json` (see the main README). **Test:** `claude plugin test mods/crows-nest`.

`tsconfig.json` extends the type files Claude Code writes beside the mod (`.claude-plugin/types/`) the first time it loads it; they are git-ignored.
