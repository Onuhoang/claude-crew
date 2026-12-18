"""The Parrot's two halves, both through the Claude Code CLI (`claude -p`) with your own Claude login.

quick(): a small, fast model with no tools that stays running between questions, so a plain question is answered in about
         a second. When a request needs tools it replies "ESCALATE: <holding line>" instead.
full():  Claude Code with a short list of tools (web search, reading files, ListAgents/SendMessage to reach the Captain chat),
         in its own folder, keeping one ongoing conversation. Anything bigger it hands to the Captain chat.
summarize(): turns a long written reply (the Captain chat's) into one or two spoken sentences.

Every run sets PARROT_HEADLESS=1 and CREW_HEADLESS=1, so the Captain-chat hooks and the crow's nest stay out of it."""
import json
import os
import queue
import shutil
import subprocess
import sys
import threading

import memory
import prompts
from config import data_dir

NO_WINDOW = 0x08000000 if sys.platform == 'win32' else 0


def find_claude():
    found = shutil.which('claude')
    if found:
        return found
    for p in ('~/.local/bin/claude.exe', '~/.local/bin/claude', '~/.claude/local/claude'):
        p = os.path.expanduser(p)
        if os.path.exists(p):
            return p
    raise SystemExit('Claude Code (the `claude` command) was not found. Install it and run `claude auth login` first.')


def _env():
    env = dict(os.environ)
    env['PARROT_HEADLESS'] = '1'
    env['CREW_HEADLESS'] = '1'
    return env


def _folder(name):
    d = os.path.join(data_dir(), name)
    os.makedirs(d, exist_ok=True)
    return d


def parse_quick(text):
    """('escalate', holding line) for an ESCALATE reply, else ('answer', text)."""
    t = (text or '').strip()
    if t.upper().startswith('ESCALATE'):
        hold = t[len('ESCALATE'):].lstrip(' :-').strip()
        return 'escalate', hold or 'On it.'
    return 'answer', t


def needs_login(result_text):
    t = str(result_text or '').lower()
    return any(w in t for w in ('/login', 'not logged in', 'please log in', 'invalid api key', 'authentication'))


# ------------------------------------------------------------------------------------------------------------ quick half
class Quick:
    """One warm `claude -p --input-format stream-json` process. Respawned when it dies, when the model changes, or after
    30 turns, so its own conversation stays short."""

    def __init__(self, cfg):
        self.cfg = cfg
        self.p = None
        self.out = None
        self.turns = 0
        self.seen = 0
        self.lock = threading.Lock()

    def _spawn(self):
        sys_prompt = prompts.fill(prompts.QUICK, self.cfg)
        self.p = subprocess.Popen(
            [find_claude(), '-p', '--input-format', 'stream-json', '--output-format', 'stream-json', '--verbose',
             '--model', self.cfg['quick_model'], '--tools', '', '--strict-mcp-config', '--no-session-persistence',
             '--settings', '{"disableAllHooks": true}', '--system-prompt', sys_prompt],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, cwd=_folder('quick'), env=_env(),
            text=True, encoding='utf-8', errors='replace', bufsize=1, creationflags=NO_WINDOW)
        self.out = queue.Queue()
        self.turns = 0
        self.seen = max(0, memory.size() - 6000)            # start knowing the recent conversation

        def pump(p, q):
            try:
                for line in p.stdout:
                    q.put(line)
            finally:
                q.put(None)
        threading.Thread(target=pump, args=(self.p, self.out), daemon=True).start()

    def warm(self):
        with self.lock:
            if self.p is None or self.p.poll() is not None:
                self._spawn()

    def stop(self):
        try:
            if self.p and self.p.poll() is None:
                self.p.kill()
        except OSError:
            pass
        self.p = None

    def ask(self, text, timeout=25):
        """('answer', text) | ('escalate', holding line) | (None, why)."""
        with self.lock:
            if self.p is None or self.p.poll() is not None or self.turns >= 30:
                self.stop()
                self._spawn()
            new, self.seen = memory.read_from(self.seen, limit=3000)
            msg = (prompts.fill(prompts.MEMORY_INTRO, self.cfg) + new + '\n[END OF SHARED MEMORY]\n\n' if new.strip() else '') + text
            line = json.dumps({'type': 'user', 'message': {'role': 'user', 'content': [{'type': 'text', 'text': msg}]}})
            try:
                self.p.stdin.write(line + '\n')
                self.p.stdin.flush()
            except OSError as e:
                self.stop()
                return None, f'quick half stopped: {e}'
            self.turns += 1
            while True:
                try:
                    raw = self.out.get(timeout=timeout)
                except queue.Empty:
                    self.stop()
                    return None, 'quick half timed out'
                if raw is None:
                    self.stop()
                    return None, 'quick half closed'
                try:
                    ev = json.loads(raw)
                except ValueError:
                    continue
                if ev.get('type') == 'result':
                    reply = str(ev.get('result') or '').strip()
                    if ev.get('is_error') or not reply:
                        return None, ('login' if needs_login(reply) else reply or 'no reply')
                    kind, said = parse_quick(reply)
                    if kind == 'answer':
                        memory.add(text, said, 'quick')
                        self.seen = memory.size()
                    return kind, said


# ------------------------------------------------------------------------------------------------------------- full half
def _state_path():
    return os.path.join(data_dir(), 'full-state.json')


def _load_state():
    try:
        with open(_state_path(), encoding='utf-8') as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def _save_state(st):
    with open(_state_path(), 'w', encoding='utf-8') as f:
        json.dump(st, f)


def _run(args, prompt, cwd, timeout):
    try:
        r = subprocess.run([find_claude()] + args, input=prompt, cwd=cwd, capture_output=True, text=True, encoding='utf-8',
                           errors='replace', timeout=timeout, env=_env(), creationflags=NO_WINDOW)
    except subprocess.TimeoutExpired:
        return {'is_error': True, 'result': 'timed out'}
    except OSError as e:
        return {'is_error': True, 'result': repr(e)}
    out = (r.stdout or '').strip()
    try:
        return json.loads(out)
    except ValueError:
        return {'is_error': True, 'result': (out or r.stderr or '').strip()[-300:]}


def full(text, cfg):
    """(spoken reply, None) or (None, problem). problem is 'login' when Claude Code needs signing in."""
    st = _load_state()
    args = ['-p', '--output-format', 'json', '--model', cfg['full_model'], '--strict-mcp-config',
            '--permission-mode', 'default', '--allowedTools', *cfg['full_allowed_tools'],
            '--append-system-prompt', prompts.fill(prompts.FULL, cfg)]
    if st.get('session_id') and int(st.get('turns', 0)) >= 20:      # a resumed session grows every turn: start fresh now and then
        st = {'seen': st.get('seen', 0)}
    context = ''
    if st.get('session_id'):
        args += ['--resume', st['session_id']]
    else:
        context = '[RECENT CONVERSATION, for context:\n' + memory.recent(limit=3000) + '\n]\n\n'
        st['seen'] = memory.size()
    new, st['seen'] = memory.read_from(int(st.get('seen', 0)), limit=4000)
    shared = prompts.fill(prompts.MEMORY_INTRO, cfg) + new + '\n[END OF SHARED MEMORY]\n\n' if new.strip() else ''
    who = cfg.get('user_name') or 'The user'
    data = _run(args, context + shared + f'{who} says: {text}', _folder('deck'), int(cfg['full_timeout_seconds']))
    old = st.get('session_id')
    if old and data.get('is_error') and 'session' in str(data.get('result', '')).lower():
        st = {'seen': memory.size()}                                 # the old session is gone: start a fresh one
        fresh = '[RECENT CONVERSATION, for context:\n' + memory.recent(limit=3000) + '\n]\n\n'
        data = _run([a for a in args if a not in ('--resume', old)], fresh + f'{who} says: {text}',
                    _folder('deck'), int(cfg['full_timeout_seconds']))
    reply = str(data.get('result', '')).strip()
    if needs_login(reply):
        return None, 'login'
    if data.get('is_error') or not reply:
        return None, reply or 'no reply'
    if data.get('session_id'):
        st['session_id'] = data['session_id']
        st['turns'] = int(st.get('turns', 0)) + 1
    memory.add(text, reply, 'full')
    st['seen'] = memory.size()
    _save_state(st)
    return reply, None


def summarize(text, cfg, timeout=40):
    """One or two spoken sentences for a long written reply, or None if the CLI can't do it right now."""
    data = _run(['-p', '--model', cfg['quick_model'], '--tools', '', '--strict-mcp-config', '--no-session-persistence',
                 '--settings', '{"disableAllHooks": true}', '--output-format', 'json'],
                prompts.fill(prompts.SUMMARY, cfg) + str(text)[:6000], _folder('summary'), timeout)
    if data.get('is_error') or not str(data.get('result', '')).strip():
        return None
    return str(data['result']).strip()
