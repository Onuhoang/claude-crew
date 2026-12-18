# Claude Crew 🏴‍☠️

**Run a whole crew of Claude Code chats like a pirate ship: one Captain you talk to, crew leads who each run part of the ship, deckhands for single jobs, cabin crew who keep everything working, a ship's log so reports never interrupt you, a crow's nest that shows who's busy, and a parrot on your shoulder you can just talk to.**

Most "multi-agent" setups spin up subagents inside one conversation and throw them away. Claude Crew is different: every crew member is a real, long-lived Claude Code chat (a *session*) that you can open, read and steer yourself. The framework is the chain of command and the rules for how the crew talks:

| On the ship | What it is | What it does |
|---|---|---|
| **Captain** | the one chat you talk to | answers, decides, hands work down |
| **Crew leads** | one chat per area of work | owns an area (e.g. brand-deal videos, your personal brand, a faceless channel) with its own files and rules |
| **Deckhands** | one chat per job | a crew lead starts one for a single video, batch or fix; it reports back when done |
| **Cabin crew** | helper chats | one supporting job for everyone: the Carpenter fixes the ship (mods), the Purser keeps the posting schedule |
| **Ship's log** | an inbox file + two scripts | reports land here instead of interrupting the Captain while you read |
| **Crow's nest** | a status band mod | shows, above the prompt in every chat, who's working, who just finished and who needs you |
| **Change of watch** | handoff rules | a chat that grows too long hands over to a fresh replica without losing anything |
| **Parrot** | a voice assistant | sits on your shoulder: say "Hey Jarvis" or hold a key, talk, and it answers out loud or passes the job to the Captain |

Built and sailed daily by a one-person content business with 20+ active chats. Everything here is the generic pattern; nothing in it is tied to that business.

## The ship

```mermaid
flowchart TD
    You((You)) <--> HM[Captain]
    P[[Parrot: voice]] <--> You
    P -- "hands jobs to" --> HM
    HM -- "start_session / SendMessage" --> D1[Crew lead: UGC]
    HM -- "start_session / SendMessage" --> D2[Crew lead: Personal brand]
    HM -- "start_session / SendMessage" --> D3[Crew lead: Faceless channel]
    D1 --> J1[Deckhand: video A]
    D1 --> J2[Deckhand: batch B]
    D2 --> J3[Deckhand: reel C]
    HM -.-> H1[Cabin crew: Carpenter, mods]
    HM -.-> H2[Cabin crew: Purser, schedule]
    J1 -- "report (auto relay)" --> D1
    D1 -- "log_note.py" --> LOG[(Ship's log)]
    D2 -- "log_note.py" --> LOG
    H2 -- "log_note.py" --> LOG
    LOG -- "read when you ask 'what's new'" --> HM
    NEST{{Crow's nest: working / finished / needs you}} -. "shown in every chat" .- You
```

Plain-text version:

```
                 You  <-->  Parrot (voice, on your shoulder)
                  |
             [ Captain ]  <-- reads the ship's log when you ask "what's new"
     ____________|_____________________________________
    |                  |                  |            \
[ Lead: UGC ]  [ Lead: Personal ] [ Lead: Faceless ]  [ Cabin crew: Carpenter, Purser, ... ]
   |      |            |
[Deck A] [Deck B]   [Deck C]       (deckhands report up to the lead that started them)

Every chat:  done / FYI  -> ship's log (wakes nobody)
             blocked     -> asks YOU in its own chat, once (the crow's nest points you there)
             urgent      -> SendMessage to the Captain
```

## How the crew talks

| Situation | Channel | Why |
|---|---|---|
| Captain hands work down | `start_session` (new chat) or `SendMessage` to the chat that already has the context | the chat with the context does the follow-up; don't re-brief a fresh one |
| A deckhand finishes | the app relays its final report to the lead that started it | automatic, nothing to do |
| A lead or cabin crew has a result, FYI or "done" | `python ships-log/log_note.py "<chat title>" "<1-3 sentences>"` | every message to the Captain starts a turn and interrupts you; a log entry wakes nobody |
| Any chat needs *your* answer | it asks you in its own chat, and only there | the crow's nest shows which chat is waiting; asking again upstream means you answer twice |
| Something is breaking right now | `SendMessage` to the Captain | the only report worth an interruption |

The full rules, with the reasons behind each, are in [docs/messaging.md](docs/messaging.md).

## What's aboard

```
templates/
  global/CLAUDE.md       ship's articles: rules every chat follows (copy to ~/.claude/CLAUDE.md)
  captain/CLAUDE.md      the Captain's own rules (its working folder)
  crew-lead/CLAUDE.md    a crew lead's rules (one folder per area)
  cabin-crew/CLAUDE.md   a helper chat's rules
  HANDOFF.md             the state file each chat keeps for the change of watch
ships-log/
  log_note.py            write an entry without waking anyone
  log_read.py            the Captain reads only the entries it hasn't seen
  test_log.py            tests (python -m unittest discover ships-log)
mods/crows-nest/         the status band (a Claude Code desktop mod)
parrot/                  the voice assistant (Windows)
docs/
  architecture.md        roles, who starts whom, sidebar layout
  messaging.md           the communication rules and why they exist
  handoff.md             the change of watch: recycling long chats without losing work
  lessons.md             rules that were learned the hard way
```

## Requirements

- **Claude Code in the Claude desktop app** (the Code tab). The multi-session tools the crew relies on (`start_session`, `SendMessage`, the session list the crow's nest reads) are part of the desktop app.
- Python 3.9+ for the ship's log (standard library only).
- The crow's nest is a Claude Code mod (function-hook plugin); mods need a Claude Code version that supports `CLAUDE_CODE_PLUGIN_DIRS`.
- The Parrot has its own requirements: see [parrot/README.md](parrot/README.md).

## Setup

1. **Clone** this repo somewhere permanent, e.g. `~/claude-crew`.
2. **Ship's articles.** Copy `templates/global/CLAUDE.md` to `~/.claude/CLAUDE.md` (or merge it into yours). Replace every `<PLACEHOLDER>`; at least `<LOG_SCRIPT>` with the full path to `ships-log/log_note.py` and `<CAPTAIN_TITLE>` with the title you'll give the Captain chat.
3. **Cabins.** Make one working folder for the Captain and one per crew lead, e.g.:
   ```
   ~/crew/captain/          <- templates/captain/CLAUDE.md
   ~/crew/ugc/              <- templates/crew-lead/CLAUDE.md
   ~/crew/personal-brand/   <- templates/crew-lead/CLAUDE.md
   ~/crew/carpenter/        <- templates/cabin-crew/CLAUDE.md
   ```
   Fill in each copy's placeholders (what it owns, its files, its rules).
4. **Ship's log location (optional).** Entries go to `~/.claude-crew/ships-log.md` by default. Set `CREW_LOG` to put the file elsewhere.
5. **Crow's nest.** Add the mod folder to `~/.claude/settings.json`, using the full path to `mods/crows-nest`:
   ```json
   { "env": { "CLAUDE_CODE_PLUGIN_DIRS": "/full/path/to/claude-crew/mods/crows-nest" } }
   ```
   Separate several mod folders with `;` on Windows or `:` elsewhere. New chats load it; open chats pick it up on their next start.
6. **Muster the crew.** In the desktop app, start the Captain chat in its folder with the title from step 2. Ask it to start each crew lead (it uses `start_session` with the folder and a short brief). Put cabin crew in their own sidebar group.
7. **The Parrot (optional).** Follow [parrot/README.md](parrot/README.md).

Check it works: in any chat, run
```
python ships-log/log_note.py "Test chat" "The log works."
```
then ask the Captain "what's new". It should read that one entry and nothing else.

## Ship's rules (design principles)

- **Real chats, not throwaway subagents.** You can open any crew member, read what happened, and correct it. Subagents are still used *inside* a chat for read-only fan-out work.
- **The chat with the context does the work.** Follow-ups go to the chat that already knows the job, not a new one.
- **Interruptions are expensive.** Results go in the log; only questions for you and real emergencies interrupt anyone.
- **Ask once, where the answer is needed.** No question travels up the chain to be asked again.
- **The app's own state beats notes.** The crow's nest reads the desktop app's session list, so it can't drift the way hand-written status files do.
- **Nothing is lost at the change of watch.** State lives in `HANDOFF.md`, not in a conversation.

## Contributing

Issues and pull requests are welcome, especially other crew-lead templates, other cabin crew, ports of the crow's nest and a Mac Parrot. Keep examples generic: no personal names, accounts, client names or local paths.

## License

[MIT](LICENSE)
