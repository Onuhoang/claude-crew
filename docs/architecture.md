# Architecture

Claude Crew organizes Claude Code chats (sessions) the way a pirate ship is run: a Captain who talks to the user, crew
leads who each run one part of the ship, deckhands who handle one job each, and cabin crew who keep the ship working for
everyone.

## Roles

| Role | How many | Lives | Started by | Reports to |
|---|---|---|---|---|
| **Captain** | 1 | for good (recycled when long) | the user | the user |
| **Crew lead** | one per area of work | for good (recycled when long) | the Captain | the ship's log |
| **Deckhand** | one per job or batch | until the job is done | its crew lead | the chat that started it (auto relay) |
| **Cabin crew** | one per supporting job | for good | the Captain or the user | the ship's log |
| **Subagent** | any | one task inside a chat | any chat | that chat, same turn |

**Why real chats and not just subagents?** A subagent's work disappears into one summary. A chat stays: the user can
open it, read every step, correct it, and come back to it next week. Subagents are still the right tool *inside* a chat
for read-only fan-out (searching, reading logs, inventories) whose result is needed in the same turn.

## Example layout

```
Sidebar group "Ship"
  Captain
  UGC lead               <- crew lead: paid brand videos
    Product demo A       <- deckhand (nested under the chat that started it)
    Batch: hooks x5      <- deckhand
  Personal brand lead    <- crew lead
    Reel: day in my life <- deckhand
  Faceless lead          <- crew lead

Sidebar group "Cabin crew"
  Carpenter              <- builds and fixes mods (the crow's nest is its work)
  Purser                 <- schedules the posts the leads hand it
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

### The ship's log (this repo, `ships-log/`)
A plain Markdown file that every chat appends to with `log_note.py`. Appending wakes nobody. The Captain reads only
the unseen entries with `log_read.py` when the user asks "what's new". A lock file makes parallel writers safe.

### The crow's nest (this repo, `mods/crows-nest/`)
A mod that draws, above the prompt of every chat, which chats need the user, which are working, and which just finished.
It reads the app's own session list, the same state the sidebar shows, so it never drifts.

### Change of watch (this repo, `docs/handoff.md`)
Rules for replacing a chat that has grown too long with a fresh replica that keeps its title, folder and sidebar place,
and picks up from its `HANDOFF.md`.

### The Parrot (this repo, `parrot/`)
A voice assistant for Windows that sits on your shoulder. Talk to it with a wake word or a hotkey: quick questions are
answered out loud right away, and anything that needs tools is handed to the Captain chat, which shares its memory.
See [parrot/README.md](../parrot/README.md).

## Flow of one request

```
User: "make three hook variations of yesterday's demo video"
  Captain        -> SendMessage to "Product demo A" (the deckhand that has the context)
  Product demo A -> asks the user ONE question in its own chat ("which hook style?")
                 (the crow's nest shows "⚠ 1 needs you: Product demo A")
  User answers there
  Product demo A -> does the work, checks it, writes one log entry
  Captain        -> next time the user asks "what's new": "Three hook variations of demo A are ready."
```

Nothing interrupted the Captain while the work ran, the question was asked once, and the result arrived where the
user looks for results.
