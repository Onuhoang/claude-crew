"""One memory for the whole Parrot: a Markdown log of everything said to it and by it, and of the Captain chat's turns.

All three halves read and write the same file:
  - the quick half (fast answers) reads the recent end before it answers,
  - the full half (Claude Code with tools) is told what it hasn't seen yet,
  - the Captain chat gets the Parrot's new lines before each turn (captain_link/memory_hook.py) and adds its own turns
    (captain_link/speak_hook.py).
So something said to one half is known to the others. Each block looks like:

  **You** (2026-01-05 12:00, quick): what's the capital of Peru
  **Parrot**: Lima.
"""
import os
import time

from config import data_dir


def log_path():
    return os.path.join(data_dir(), 'conversation.md')


def add(text, reply, tag='', path=None):
    """Appends one exchange: what you said, and the answer. tag says who answered (quick, full or captain), so each half
    can skip the turns it already knows."""
    path = path or log_path()
    when = time.strftime('%Y-%m-%d %H:%M')
    block = f'**You** ({when}{", " + tag if tag else ""}): ' + ' '.join(str(text).split()) + '\n'
    if reply:
        block += f'**{"Captain" if tag == "captain" else "Parrot"}**: ' + ' '.join(str(reply).split()) + '\n'
    with open(path, 'a', encoding='utf-8', newline='\n') as f:     # the same bytes on every platform
        f.write(block + '\n')


def size(path=None):
    path = path or log_path()
    return os.path.getsize(path) if os.path.exists(path) else 0


def read_from(offset, path=None, limit=6000):
    """The log from byte offset on (at most `limit` characters, newest kept), and the new end offset."""
    path = path or log_path()
    end = size(path)
    if end <= offset:
        return '', end
    with open(path, 'rb') as f:
        f.seek(offset)
        text = f.read().decode('utf-8', errors='replace').replace('\r\n', '\n')
    return text[-limit:], end


def recent(path=None, limit=3000, skip_tag=None):
    """The last `limit` characters of whole blocks, leaving out blocks tagged skip_tag."""
    text, _ = read_from(max(0, size(path) - limit * 3), path, limit * 3)
    blocks = [b for b in text.split('\n\n') if b.strip()]
    if text and not text.startswith('**'):
        blocks = blocks[1:]                                   # the first block was cut in half
    if skip_tag:
        blocks = [b for b in blocks if f', {skip_tag})' not in b.split('\n', 1)[0]]
    out = '\n\n'.join(blocks)
    return out[-limit:]
