# Architecture

Headmaster organizes Claude Code chats (sessions) the way a school is organized: one person at the top who talks to the
user, departments that each own an area, classes that each handle one piece of work, and staff who support everyone.

## Roles

| Role | How many | Lives | Started by | Reports to |
|---|---|---|---|---|
| **Headmaster** | 1 | for good (recycled when long) | the user | the user |
| **Domain chat** | one per area of work | for good (recycled when long) | the headmaster | the inbox |
| **Job chat** | one per job or batch | until the job is done | its domain chat | the chat that started it (auto relay) |
| **Helper chat** | one per supporting job | for good | the headmaster or the user | the inbox |
| **Subagent** | any | one task inside a chat | any chat | that chat, same turn |

**Why real chats and not just subagents?** A subagent's work disappears into one summary. A chat stays: the user can
open it, read every step, correct it, and come back to it next week. Subagents are still the right tool *inside* a chat
for read-only fan-out (searching, reading logs, inventories) whose result is needed in the same turn.

## Example layout

```
Sidebar group "School"
  Headmaster
  UGC                    <- domain: paid brand videos
    Product demo A       <- job chat (nested under the chat that started it)
    Batch: hooks x5      <- job chat
  Personal brand         <- domain
    Reel: day in my life <- job chat
  Faceless channel       <- domain

Sidebar group "Helpers"
  Mods workshop          <- builds and fixes mods (the status band lives here)
  Scheduler              <- posts what the domains hand it
```

Each chat has its own working folder and its own `CLAUDE.md` (role rules) on top of the shared
`~/.claude/CLAUDE.md` (how everyone works together). Each keeps a `HANDOFF.md` with its state.

## The pieces

### Messaging (built into the desktop app)
- `start_session`: starts a new chat with a brief. The new chat nests under the one that started it, and its final report
  is relayed back automatically.
- `SendMessage` (to a `local_...` session id): queues a message into another chat. It starts a turn there, so it is an
  interruption: used for handing work down and for emergencies, not for reports.
- `list_sessions`: who exists, who is running, who is waiting on the user.

### The inbox (this repo, `inbox/`)
A plain Markdown file that every chat appends to with `inbox_note.py`. Appending wakes nobody. The headmaster reads only
the unseen notes with `inbox_read.py` when the user asks "what's new". A lock file makes parallel writers safe.

### The status band (this repo, `mods/chat-status/`)
A mod that draws, above the prompt of every chat, which chats need the user, which are working, and which just finished.
It reads the app's own session list, the same state the sidebar shows, so it never drifts.

### Handoff (this repo, `docs/handoff.md`)
Rules for replacing a chat that has grown too long with a fresh replica that keeps its title, folder and sidebar place,
and picks up from its `HANDOFF.md`.

## Flow of one request

```
User: "make three hook variations of yesterday's demo video"
  Headmaster   -> SendMessage to "Product demo A" (the job chat that has the context)
  Product demo A -> asks the user ONE question in its own chat ("which hook style?")
                 (the band shows "⚠ 1 needs you: Product demo A")
  User answers there
  Product demo A -> does the work, checks it, writes one inbox line
  Headmaster   -> next time the user asks "what's new": "Three hook variations of demo A are ready."
```

Nothing interrupted the headmaster while the work ran, the question was asked once, and the result arrived where the
user looks for results.
