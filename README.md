# Headmaster

**A multi-session framework for Claude Code: one headmaster chat you talk to, domain chats under it, helper chats beside it, and simple rules for how they talk to each other without burying you in messages.**

Most "multi-agent" setups spin up subagents inside one conversation and throw them away. Headmaster is different: every agent is a real, long-lived Claude Code chat (a *session*) that you can open, read and steer yourself. The framework is the org chart and the etiquette between them:

- **A headmaster** that you talk to. It answers, decides, and hands work down.
- **Domain chats** that each own one area of your work (for example: brand-deal videos, your personal brand, a faceless channel). They keep their own context, files and rules.
- **Job chats** that a domain chat starts for one video, one batch or one fix, and that report back when they finish.
- **Helper chats** that do one supporting job for everyone: an inbox, a mods workshop, a scheduler.
- **An inbox** so reports land in a file instead of interrupting the headmaster while you're reading.
- **A status band** above the prompt that shows, in every chat, which chats are working, which just finished and which are waiting on you.
- **Handoff rules** so a chat that gets too long hands its work to a fresh replica instead of losing it.

It was built and run daily for a one-person content business with 20+ active chats. Everything here is the generic pattern; nothing in it is tied to that business.

## The hierarchy

```mermaid
flowchart TD
    You((You)) <--> HM[Headmaster chat]
    HM -- "start_session / SendMessage" --> D1[Domain: UGC]
    HM -- "start_session / SendMessage" --> D2[Domain: Personal brand]
    HM -- "start_session / SendMessage" --> D3[Domain: Faceless channel]
    D1 --> J1[Job: video A]
    D1 --> J2[Job: batch B]
    D2 --> J3[Job: reel C]
    HM -.-> H1[Helper: Mods workshop]
    HM -.-> H2[Helper: Scheduler]
    J1 -- "report (auto relay)" --> D1
    D1 -- "inbox_note.py" --> INBOX[(inbox.md)]
    D2 -- "inbox_note.py" --> INBOX
    H2 -- "inbox_note.py" --> INBOX
    INBOX -- "read when you ask 'what's new'" --> HM
    BAND{{Status band: working / finished / needs you}} -. "shown in every chat" .- You
```

Plain-text version:

```
                         You
                          |
                    [ Headmaster ]  <-- reads the inbox when you ask "what's new"
             _____________|______________________________
            |                 |                |          \
     [ Domain: UGC ]  [ Domain: Personal ] [ Domain: Faceless ]  [ Helpers: mods, scheduler, ... ]
        |       |            |
   [Job: A] [Job: B]     [Job: C]          (job chats report up to the chat that started them)

   Every chat:  done / FYI  -> inbox.md (wakes nobody)
                blocked     -> asks YOU in its own chat, once
                urgent      -> SendMessage to the headmaster
```

## How sessions talk

| Situation | Channel | Why |
|---|---|---|
| Headmaster hands work down | `start_session` (new chat) or `SendMessage` to the chat that already has the context | the chat with the context does the follow-up; don't re-brief a fresh one |
| A job chat finishes | the app relays its final report to the chat that started it | automatic, nothing to do |
| A domain or helper chat has a result, FYI or "done" | `python inbox/inbox_note.py "<chat title>" "<1-3 sentences>"` | every message to the headmaster starts a turn and interrupts you; a file wakes nobody |
| Any chat needs *your* answer | it asks you in its own chat, and only there | the status band shows you which chat is waiting; asking again upstream means you answer twice |
| Something is breaking right now | `SendMessage` to the headmaster | the only report worth an interruption |

The full rules, with the reasons behind each, are in [docs/messaging.md](docs/messaging.md).

## What's in the box

```
templates/
  global/CLAUDE.md       rules every chat follows (copy to ~/.claude/CLAUDE.md)
  headmaster/CLAUDE.md   the headmaster's own rules (its working folder)
  domain/CLAUDE.md       a domain chat's rules (one folder per domain)
  helper/CLAUDE.md       a helper chat's rules
  HANDOFF.md             the state file a chat keeps so a fresh replica can take over
inbox/
  inbox_note.py          leave a note for the headmaster without waking it
  inbox_read.py          the headmaster reads only the notes it hasn't seen
  test_inbox.py          tests (python -m unittest)
mods/chat-status/        the status band (a Claude Code desktop mod)
docs/
  architecture.md        roles, who starts whom, sidebar layout
  messaging.md           the communication rules and why they exist
  handoff.md             recycling long chats without losing work
  lessons.md             rules that were learned the hard way
```

## Requirements

- **Claude Code in the Claude desktop app** (the Code tab). The multi-session tools the framework relies on (`start_session`, `SendMessage`, the session list the band reads) are part of the desktop app.
- Python 3.9+ for the inbox scripts (standard library only).
- The status band is a Claude Code mod (function-hook plugin). Mods need a Claude Code version that supports `CLAUDE_CODE_PLUGIN_DIRS`.

## Setup

1. **Clone** this repo somewhere permanent, e.g. `~/headmaster`.
2. **Global rules.** Copy `templates/global/CLAUDE.md` to `~/.claude/CLAUDE.md` (or merge it into yours). Replace every `<PLACEHOLDER>`; at least `<INBOX_SCRIPT>` with the full path to `inbox/inbox_note.py` and `<HEADMASTER_TITLE>` with the title you'll give the headmaster chat.
3. **Folders.** Make one working folder for the headmaster and one per domain, e.g.:
   ```
   ~/work/headmaster/      <- templates/headmaster/CLAUDE.md
   ~/work/ugc/             <- templates/domain/CLAUDE.md
   ~/work/personal-brand/  <- templates/domain/CLAUDE.md
   ~/work/helpers/mods/    <- templates/helper/CLAUDE.md
   ```
   Fill in each copy's placeholders (domain name, what it owns, its files).
4. **Inbox location (optional).** Notes go to `~/.headmaster/inbox.md` by default. Set `HEADMASTER_INBOX` to put the file elsewhere.
5. **Status band.** Add the mod folder to your Claude Code settings (`~/.claude/settings.json`), using the full path to `mods/chat-status`:
   ```json
   { "env": { "CLAUDE_CODE_PLUGIN_DIRS": "/full/path/to/headmaster/mods/chat-status" } }
   ```
   Separate several mod folders with `;` on Windows or `:` elsewhere. New chats load it; open chats pick it up on their next start.
6. **Start the chats.** In the desktop app, start the headmaster chat in its folder and give it the title you used in step 2. Ask it to start each domain chat (it uses `start_session` with the folder and a short brief). Put helpers in their own sidebar group.

Check it works: in any chat, run
```
python inbox/inbox_note.py "Test chat" "Inbox works."
```
then ask the headmaster "what's new". It should read that one note and nothing else.

## Design principles

- **Real chats, not throwaway subagents.** You can open any of them, read what happened, and correct it. Subagents are still used *inside* a chat for read-only fan-out work.
- **The chat with the context does the work.** Follow-ups go to the chat that already knows the job, not a new one.
- **Interruptions are expensive.** Results go to a file; only questions for you and real emergencies interrupt anyone.
- **Ask once, where the answer is needed.** No question travels up the tree to be asked again.
- **The app's own state beats notes.** The band reads the desktop app's session list, so it can't drift the way hand-written status files do.
- **Nothing is lost when a chat is recycled.** State lives in `HANDOFF.md`, not in a conversation.

## Contributing

Issues and pull requests are welcome, especially other domain templates, other helper chats, and ports of the status band. Keep examples generic: no personal names, accounts, client names or local paths.

## License

[MIT](LICENSE)
