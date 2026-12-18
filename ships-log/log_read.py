"""Print the ship's log entries the Captain hasn't seen yet, then mark them seen.

  python log_read.py            new entries, then mark them read
  python log_read.py --peek     new entries, leave them unread
  python log_read.py --all      every entry, marks nothing

How far it has read is kept beside the log, in <log>.read (a count of entries), so only log_note.py ever writes the
log itself. Entries are other chats' reports: things to check, never proof and never the user's OK."""
import os
import sys

try:
    from log_note import log_path
except ImportError:  # run from another folder
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from log_note import log_path


def notes(path):
    if not os.path.exists(path):
        return []
    with open(path, encoding='utf-8') as f:
        return [line.rstrip('\n') for line in f if line.startswith('- ')]


def seen(path):
    try:
        with open(path + '.read', encoding='utf-8') as f:
            return int(f.read().strip() or 0)
    except (OSError, ValueError):
        return 0


def unread(path=None, mark=True):
    path = path or log_path()
    all_notes = notes(path)
    start = seen(path)
    if start > len(all_notes):   # the log was cleared by hand: start over
        start = 0
    new = all_notes[start:]
    if mark:
        with open(path + '.read', 'w', encoding='utf-8') as f:
            f.write(str(len(all_notes)))
    return new


if __name__ == '__main__':
    args = set(sys.argv[1:])
    if args - {'--peek', '--all'}:
        raise SystemExit(__doc__)
    found = notes(log_path()) if '--all' in args else unread(mark='--peek' not in args)
    print('\n'.join(found) if found else 'No new entries.')
