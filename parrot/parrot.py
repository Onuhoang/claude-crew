"""The Parrot: a voice companion for your Claude Crew.

  python parrot.py            start listening (run setup_parrot.py once first)

Say the wake word or hold the talk key, and speak. Quick questions are answered out loud right away by the quick half;
anything that needs tools goes to the full half, which can hand jobs to your Captain chat. It also speaks the Captain
chat's replies, through a small local port that only this computer's own scripts can reach."""
import json
import os
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import brain  # noqa: E402
import config  # noqa: E402
from config import data_dir  # noqa: E402


def log(*parts):
    line = time.strftime('%H:%M:%S ') + ' '.join(str(p) for p in parts)
    print(line, flush=True)
    with open(os.path.join(data_dir(), 'parrot.log'), 'a', encoding='utf-8') as f:
        f.write(line + '\n')


class Parrot:
    def __init__(self, cfg):
        from listen import Listener
        from speech import Ears, Voice
        self.cfg = cfg
        self.voice = Voice(cfg)
        self.ears = Ears(cfg)
        self.quick = brain.Quick(cfg)
        self.listener = Listener(cfg, self.voice)
        self.say_lock = threading.Lock()

    def say(self, text):
        if not text:
            return
        log('says:', text)
        with self.say_lock:
            self.voice.say(text)

    def problem(self, why):
        log('problem:', why)
        if why == 'login':
            self.say("I can't reach Claude. Run claude auth login, then try me again.")
        elif 'timed out' in str(why):
            self.say('That took too long, so I stopped. Try asking again.')
        else:
            self.say("Something went wrong on my side. It's in my log.")

    def handle(self, text):
        log('heard:', text)
        kind, said = self.quick.ask(text)
        if kind == 'answer':
            self.say(said)
            return
        if kind == 'escalate':
            threading.Thread(target=self.say, args=(said,), daemon=True).start()   # the holding line plays while it works
        else:
            log('quick half could not answer:', said, '- trying the full half')
        reply, why = brain.full(text, self.cfg)
        if reply:
            self.say(reply)
        else:
            self.problem(why)

    def speak_for_captain(self, text, summarize):
        """The Captain chat's reply, spoken (as a short gist when summarize is set)."""
        if summarize:
            text = brain.summarize(text, self.cfg) or text.split('\n\n', 1)[0][:400]
        self.say(text)

    def run(self):
        log('waking up: loading ears, voice and the quick half')
        self.ears.load()
        self.voice.load()
        self.quick.warm()
        self.listener.start()
        serve(self)
        name = self.cfg.get('user_name')
        self.say(f'All hands on deck{", " + name if name else ""}.')
        how = f'say "{self.cfg["wake_word"].replace("_", " ")}" or ' if self.cfg.get('wake_word') else ''
        log(f'ready: {how}hold {self.cfg["hotkey"].upper()} and talk. Ctrl+C to stop.')
        while True:
            audio = self.listener.next_request()
            if audio is None:
                continue
            text = self.ears.transcribe(audio)
            if len(text) < 2:
                continue
            try:
                self.handle(text)
            except Exception as e:                       # one bad request never takes the Parrot down
                log('error:', repr(e))
                self.problem(repr(e))


def serve(parrot):
    """POST /speak {"text": "...", "summarize": true}: used by captain_link/speak_hook.py. Only this computer's own
    scripts get in: a request from a web page (which always carries Origin or Sec-Fetch headers) is refused."""
    port = int(parrot.cfg['port'])

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def _local(self):
            host = (self.headers.get('Host') or '').lower()
            web = any(self.headers.get(h) is not None for h in ('Origin', 'Referer', 'Sec-Fetch-Site', 'Sec-Fetch-Mode'))
            return not web and host in (f'127.0.0.1:{port}', f'localhost:{port}')

        def do_POST(self):
            try:
                n = int(self.headers.get('Content-Length') or 0)
            except ValueError:
                n = -1
            if not self._local() or self.path != '/speak' or not 0 < n <= 200_000:
                self.send_response(403)
                self.end_headers()
                return
            try:
                data = json.loads(self.rfile.read(n))
                text = str(data['text'])[:8000]
            except (ValueError, KeyError, TypeError):
                self.send_response(400)
                self.end_headers()
                return
            threading.Thread(target=parrot.speak_for_captain, args=(text, bool(data.get('summarize'))), daemon=True).start()
            self.send_response(204)
            self.end_headers()

    server = ThreadingHTTPServer(('127.0.0.1', port), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server


def main():
    if not os.path.exists(config.CONFIG):
        raise SystemExit('No config.json yet: run `python setup_parrot.py` first.')
    cfg = config.load()
    p = Parrot(cfg)
    try:
        p.run()
    except KeyboardInterrupt:
        log('going to sleep')
    finally:
        p.quick.stop()
        p.listener.close()


if __name__ == '__main__':
    main()
