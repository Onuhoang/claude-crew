"""Claude Code Stop hook for the Captain chat: the Parrot reads the Captain's reply aloud, and remembers the exchange.

At the end of each Captain-chat turn it:
  1. adds your message and the Captain's reply to the shared log, so the Parrot knows what happened in the chat;
  2. asks the running Parrot to say the gist of the reply out loud (when speak_captain_replies is on).
setup_parrot.py installs it in the Captain folder's .claude/settings.json. Instant and silent when the Parrot isn't running; it
never blocks the chat."""
import json
import os
import sys
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import config  # noqa: E402
import memory  # noqa: E402


def _text(content):
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return '\n'.join(b.get('text', '') for b in content if isinstance(b, dict) and b.get('type') == 'text')
    return ''


def last_turn(transcript_path):
    """(your message that started the last turn, the chat's final reply text) from a Claude Code transcript."""
    prompt, reply = '', []
    with open(transcript_path, encoding='utf-8') as f:
        for line in f:
            try:
                o = json.loads(line)
            except ValueError:
                continue
            if not isinstance(o, dict) or o.get('isSidechain'):
                continue
            msg = o.get('message') if isinstance(o.get('message'), dict) else {}
            content = msg.get('content')
            if o.get('type') == 'user':
                if isinstance(content, list) and any(isinstance(b, dict) and b.get('type') == 'tool_result' for b in content):
                    continue                                     # a tool's answer, not a new turn
                prompt, reply = _text(content).strip(), []
            elif o.get('type') == 'assistant':
                t = _text(content).strip()
                if t:
                    reply.append(t)
    return prompt, (reply[-1] if reply else '')


def speak(text, port):
    req = urllib.request.Request(f'http://127.0.0.1:{port}/speak', data=json.dumps({'text': text, 'summarize': True}).encode(),
                                 headers={'Content-Type': 'application/json'}, method='POST')
    try:
        urllib.request.urlopen(req, timeout=1).close()
    except OSError:
        pass                                                     # the Parrot isn't running: nothing to do


def main():
    if os.environ.get('PARROT_HEADLESS'):
        return
    data = json.loads(sys.stdin.read() or '{}')
    path = data.get('transcript_path')
    if not path or not os.path.exists(path):
        return
    prompt, reply = last_turn(path)
    if not reply:
        return
    memory.add(prompt or '(a message from another chat)', reply, 'captain')
    cfg = config.load()
    if cfg.get('speak_captain_replies'):
        speak(reply, int(cfg['port']))


if __name__ == '__main__':
    try:
        main()
    except Exception:
        pass
