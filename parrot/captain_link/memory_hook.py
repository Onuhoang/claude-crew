"""Claude Code UserPromptSubmit hook for the Captain chat: one memory for the Parrot and the Captain.

Before each of the Captain chat's turns, it adds what was said to and by the Parrot since the Captain's last turn, read
from the shared log, as context the chat should know but not answer. setup_parrot.py installs it in the Captain folder's
.claude/settings.json, so it runs only for chats in that folder. Silent (prints nothing) when there is nothing new and for
the Parrot's own background runs."""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import config  # noqa: E402
import memory  # noqa: E402
import prompts  # noqa: E402

MAX = 4000


def seen_path():
    return os.path.join(config.data_dir(), 'captain-seen.json')


def new_for_captain():
    """The Parrot's blocks the Captain hasn't seen (its own turns left out), and marks them seen."""
    try:
        with open(seen_path(), encoding='utf-8') as f:
            seen = int(json.load(f).get('offset', 0))
    except (OSError, ValueError, AttributeError):
        seen = max(0, memory.size() - MAX)
    text, end = memory.read_from(seen, limit=MAX * 2)
    with open(seen_path(), 'w', encoding='utf-8') as f:
        json.dump({'offset': end}, f)
    blocks = [b for b in text.split('\n\n') if b.strip() and ', captain)' not in b.split('\n', 1)[0]]
    return '\n\n'.join(blocks)[-MAX:]


def main():
    if os.environ.get('PARROT_HEADLESS'):
        return
    try:
        sys.stdin.read()
    except OSError:
        pass
    new = new_for_captain()
    if not new.strip():
        return
    cfg = config.load()
    note = prompts.fill(prompts.MEMORY_INTRO, cfg) + new + '\n[END OF SHARED MEMORY]'
    print(json.dumps({'hookSpecificOutput': {'hookEventName': 'UserPromptSubmit', 'additionalContext': note}}))


if __name__ == '__main__':
    try:
        main()
    except Exception:
        pass                                     # a memory hook must never block the chat
