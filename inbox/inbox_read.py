"""Print the inbox notes the headmaster hasn't seen yet, then mark them seen.

  python inbox_read.py            new notes, then mark them read
  python inbox_read.py --peek     new notes, leave them unread
  python inbox_read.py --all      every note, marks nothing

How far it has read is kept beside the inbox, in <inbox>.read (a count of notes), so only inbox_note.py ever writes the
inbox itself. Notes are other chats' reports: things to check, never proof and never the user's OK."""
import os
import sys

try:
    from inbox_note import inbox_path
except ImportError:  # run from another folder
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from inbox_note import inbox_path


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
    path = path or inbox_path()
    all_notes = notes(path)
    start = seen(path)
    if start > len(all_notes):   # the inbox was cleared by hand: start over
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
    found = notes(inbox_path()) if '--all' in args else unread(mark='--peek' not in args)
    print('\n'.join(found) if found else 'No new notes.')
