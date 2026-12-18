"""Write an entry in the ship's log for the Captain, without interrupting it.

Every message sent to the Captain chat starts a turn there and pops up while you're reading. Reports that need no answer
("done", "moved", "FYI") go here instead: this script only adds a line to the log file, so no chat wakes up. The Captain
reads the new entries when you ask "what's new" (see log_read.py).

  python log_note.py "<your chat's title>" "<the result, 1-3 short sentences>"

The log is ~/.claude-crew/ships-log.md, or the file named by the CREW_LOG environment variable.
Standard library only; safe when several chats write at the same moment (a lock file keeps it to one writer)."""
import os
import sys
import time

MARK = '<!-- add new notes above this line -->'
HEADER = "# Ship's log\n\nEntries from the crew, oldest first. Written by log_note.py.\n\n"


def log_path():
    return os.environ.get('CREW_LOG') or os.path.join(os.path.expanduser('~'), '.claude-crew', 'ships-log.md')


def _lock(path):
    lock = path + '.lock'
    for _ in range(100):
        try:
            os.close(os.open(lock, os.O_CREAT | os.O_EXCL))
            return lock
        except FileExistsError:
            try:
                if time.time() - os.path.getmtime(lock) > 10:   # left behind by a crash
                    os.remove(lock)
                    continue
            except OSError:
                pass
            time.sleep(0.1)
    raise SystemExit('the log is busy, try again')


def add(chat, text, path=None):
    """Adds one note above the marker line. Returns the note's header ("YYYY-MM-DD HH:MM | chat")."""
    path = path or log_path()
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    lock = _lock(path)
    try:
        if os.path.exists(path):
            with open(path, encoding='utf-8') as f:
                s = f.read()
        else:
            s = HEADER + MARK + '\n'
        if MARK not in s:
            s = s.rstrip() + '\n' + MARK + '\n'
        head = f"{time.strftime('%Y-%m-%d %H:%M')} | {' '.join(chat.split())[:80]}"
        note = f"- {head} | {' '.join(text.replace(MARK, '').split())[:1500]}\n"
        i = s.rindex(MARK)
        with open(path + '.new', 'w', encoding='utf-8') as f:
            f.write(s[:i] + note + s[i:])
        os.replace(path + '.new', path)
        return head
    finally:
        os.remove(lock)


if __name__ == '__main__':
    if len(sys.argv) != 3 or not sys.argv[2].strip():
        raise SystemExit(__doc__)
    add(sys.argv[1], sys.argv[2])
    print('Logged. The Captain reads it next time you ask what\'s new.')
