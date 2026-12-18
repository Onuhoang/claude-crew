# Change of watch: recycling a long chat without losing work

A chat that runs for weeks grows long. Long chats cost more per message, get compacted (summarized) automatically, and
can slow the app down. Claude Crew's answer is a change of watch: state lives in a file, and a long chat is replaced by a fresh replica that
reads that file.

## The state file

Every chat keeps `HANDOFF.md` in its folder ([template](../templates/HANDOFF.md)): current state, next step, what waits
on the user, the user's latest asks **in their own words**, open tasks, decisions made, things ruled out, and a log.
It is updated at the end of each block of work, so a handoff is never a scramble.

## When to hand off

- **Crew leads and cabin crew:** on the urgent context warning (for example at 85% of the window), or when the app slows
  down while that chat streams. Ignore early warnings and keep working.
- **The Captain:** let it compact a few times (about 3). Then tell the user in one line and hand off only when the user
  says so; the Captain is the chat they live in.
- **A new job is not a handoff.** A new video or batch gets its own deckhand from the start.

## How to hand off

1. **Finish the step you're on.** Never stop mid-write, mid-upload or mid-render.
2. **Update `HANDOFF.md`.**
3. **Start the replica:** `start_session` with context "fresh", the **same title**, the same folder, and a short brief:
   "Read HANDOFF.md in this folder; next step is X."
4. **Put it where the old one was:** read the old chat's sidebar group and move the new chat into it, so the sidebar
   doesn't fill with strays.
5. **Detach** the new chat and any deckhands the old one started, so they stand on their own (deleting a chat can archive
   the chats nested under it).
6. **Rename** the old chat "<title> (old)" and stop working in it.
7. **Delete the old chat only when it's safe** (below). A chat can't delete itself: the new chat does it, after the old one
   confirms the checklist is done, and the user approves the delete.
8. **Repoint anything that finds the chat by id or link** (scripts, shortcuts, config).

## Safe to delete?

Before deleting the old chat, check that nothing lives only in it:

- [ ] Files in its scratch or temp folder that are needed later are copied somewhere durable.
- [ ] Links or junctions it created are removed link-only (never a recursive delete through a link).
- [ ] Chats nested under it are detached (or the user confirmed they can go).
- [ ] Its `HANDOFF.md` is current and the replica has read it.

After any delete, run `list_sessions` and unarchive anything that disappeared by accident.

## Never clean up someone else's work

Old-looking files, boards, notes or chats are not stale until the chat that owns them is deleted. A chat that "tidies"
another chat's work because it looks finished destroys context the owner still needs.
