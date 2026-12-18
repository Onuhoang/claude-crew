# Lessons

Rules that were added after something went wrong running 20+ chats every day. Each one is in the templates; this page is
the "why".

**Status written by chats goes stale; the app's own state doesn't.**
The first status band read small "I'm waiting on the user" files that each chat wrote. Chats forgot to clear them, so
answered chats stayed listed and a chat that really was waiting got missed. Reading the desktop app's session list, the
same flag the sidebar uses, fixed it for good.

**An empty crow's nest still shows.**
When the mod had nothing to show, the app still drew an empty bar, which looked broken. Now it draws nothing at all.

**Reports interrupt.**
Before the ship's log, every finished job messaged the Captain, and its conversation became a wall of reports the user
didn't want to read. The ship's log made reports silent; the Captain reads them on request.

**A question asked twice is a bug.**
A nested chat sent its question upward "to be safe"; the parent asked the user again. Now questions stay where the answer
is needed, and the crow's nest points the user there.

**Rules nobody reads don't exist.**
The ship's log rule lived in one chat's notes for two weeks, so most chats never used it. Rules that every chat must follow go
in the global `~/.claude/CLAUDE.md`, nowhere else.

**One-off checks must close themselves.**
A scheduled check ended on a question and sat "needs you" for days in a chat nobody could find. Every scheduled or
background check now ends with a log entry and no question.

**Never invent to fill a gap.**
A chat that can't find a file, fact or step says so in one line. Filling the gap with a plausible stand-in looks finished
and is wrong in a way nobody notices until later.

**The chat with the context does the follow-up.**
Fresh chats for every follow-up meant re-explaining everything. Follow-ups now go to the chat that already knows.

**Cheap work on a cheap model.**
Log reading, inventories and bulk renames went to a subagent on a small model; the main model kept the judgment calls, and long command output stayed out of the expensive chat.

**Deleting a chat can take others with it.**
Deleting an old chat archived the chats nested under it. Detach first, check `list_sessions` after.
