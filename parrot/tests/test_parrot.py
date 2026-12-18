"""python -m unittest discover parrot/tests   (no microphone, speaker, models or Claude needed)"""
import io
import json
import os
import sys
import tempfile
import unittest
from unittest import mock

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, 'captain_link'))


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.env = mock.patch.dict(os.environ, {'PARROT_HOME': self.tmp.name})
        self.env.start()
        os.environ.pop('PARROT_HEADLESS', None)

    def tearDown(self):
        self.env.stop()
        self.tmp.cleanup()


class QuickReplies(unittest.TestCase):
    def test_escalate_with_holding_line(self):
        import brain
        self.assertEqual(brain.parse_quick('ESCALATE: On it, one sec.'), ('escalate', 'On it, one sec.'))

    def test_escalate_without_holding_line(self):
        import brain
        self.assertEqual(brain.parse_quick('ESCALATE'), ('escalate', 'On it.'))

    def test_plain_answer(self):
        import brain
        self.assertEqual(brain.parse_quick('  Lima. '), ('answer', 'Lima.'))

    def test_login_problems_are_recognised(self):
        import brain
        self.assertTrue(brain.needs_login('Invalid API key · Please run /login'))
        self.assertFalse(brain.needs_login('Lima.'))


class Sentences(unittest.TestCase):
    def test_split_and_join_short(self):
        from speech import sentences
        self.assertEqual(sentences('Hi. I found three things!  Do you want them now?'),
                         ['Hi. I found three things!', 'Do you want them now?'])
        self.assertEqual(sentences('All done. Ok.'), ['All done. Ok.'])


class Memory(Base):
    def test_add_and_read_from(self):
        import memory
        memory.add('what time is it', 'Half past two.', 'quick')
        first = memory.size()
        memory.add('and in Lima', 'Half past one there.', 'full')
        new, end = memory.read_from(first)
        self.assertIn('and in Lima', new)
        self.assertNotIn('what time is it', new)
        self.assertEqual(end, memory.size())

    def test_recent_skips_a_tag(self):
        import memory
        memory.add('one', 'A.', 'quick')
        memory.add('two', 'B.', 'captain')
        text = memory.recent(skip_tag='captain')
        self.assertIn('one', text)
        self.assertNotIn('two', text)
        self.assertIn('**Captain**: B.', memory.recent())


class Prompts(unittest.TestCase):
    def test_fill(self):
        import prompts
        out = prompts.fill(prompts.FULL, {'name': 'Polly', 'user_name': 'Sam', 'captain_title': 'Bridge'})
        self.assertIn('You are Polly', out)
        self.assertIn("named exactly 'Bridge'", out)
        self.assertNotIn('{', out)

    def test_both_halves_share_one_ability_list(self):
        import prompts
        self.assertIn(prompts.ABILITIES, prompts.QUICK)
        self.assertIn(prompts.ABILITIES, prompts.FULL)


class Config(Base):
    def test_load_merges_on_top_of_the_example(self):
        import config
        path = os.path.join(self.tmp.name, 'config.json')
        with open(path, 'w', encoding='utf-8') as f:
            json.dump({'user_name': 'Sam', 'extra': 1}, f)
        cfg = config.load(path)
        self.assertEqual(cfg['user_name'], 'Sam')
        self.assertEqual(cfg['extra'], 1)
        self.assertEqual(cfg['hotkey'], 'f9')


class CaptainLink(Base):
    def test_link_keeps_other_settings_and_runs_twice_safely(self):
        import setup_parrot
        folder = os.path.join(self.tmp.name, 'captain')
        os.makedirs(os.path.join(folder, '.claude'))
        with open(os.path.join(folder, '.claude', 'settings.json'), 'w', encoding='utf-8') as f:
            json.dump({'model': 'opus', 'hooks': {'Stop': [{'hooks': [{'type': 'command', 'command': 'mine'}]}]}}, f)
        with mock.patch('builtins.print'):
            setup_parrot.link_captain(folder)
            path = setup_parrot.link_captain(folder)
        with open(path, encoding='utf-8') as f:
            s = json.load(f)
        self.assertEqual(s['model'], 'opus')
        stop = [h['command'] for g in s['hooks']['Stop'] for h in g['hooks']]
        self.assertEqual(stop[0], 'mine')
        self.assertEqual(sum('speak_hook.py' in c for c in stop), 1)
        self.assertEqual(sum('memory_hook.py' in h['command'] for g in s['hooks']['UserPromptSubmit'] for h in g['hooks']), 1)

    def test_memory_hook_passes_only_new_parrot_lines(self):
        import memory
        import memory_hook
        memory.add('old question', 'Old answer.', 'quick')
        memory_hook.new_for_captain()                           # the Captain has now seen everything so far
        memory.add('new question', 'New answer.', 'full')
        memory.add('captain turn', 'Captain reply.', 'captain')
        new = memory_hook.new_for_captain()
        self.assertIn('new question', new)
        self.assertNotIn('old question', new)
        self.assertNotIn('captain turn', new)                   # its own turns it already knows
        self.assertEqual(memory_hook.new_for_captain(), '')

    def test_speak_hook_reads_the_last_turn(self):
        import speak_hook
        path = os.path.join(self.tmp.name, 't.jsonl')
        lines = [
            {'type': 'user', 'message': {'role': 'user', 'content': 'first'}},
            {'type': 'assistant', 'message': {'content': [{'type': 'text', 'text': 'Old reply.'}]}},
            {'type': 'user', 'message': {'role': 'user', 'content': 'check the build'}},
            {'type': 'assistant', 'message': {'content': [{'type': 'tool_use', 'name': 'Bash', 'input': {}}]}},
            {'type': 'user', 'message': {'content': [{'type': 'tool_result', 'content': 'ok'}]}},
            {'type': 'assistant', 'message': {'content': [{'type': 'text', 'text': 'The build passes.'}]}},
            {'type': 'assistant', 'isSidechain': True, 'message': {'content': [{'type': 'text', 'text': 'helper'}]}},
        ]
        with open(path, 'w', encoding='utf-8') as f:
            f.write('\n'.join(json.dumps(x) for x in lines))
        self.assertEqual(speak_hook.last_turn(path), ('check the build', 'The build passes.'))

    def test_hooks_stay_silent_for_the_parrots_own_runs(self):
        import memory
        import memory_hook
        memory.add('q', 'A.', 'quick')
        os.environ['PARROT_HEADLESS'] = '1'
        out = io.StringIO()
        with mock.patch('sys.stdout', out):
            memory_hook.main()
        self.assertEqual(out.getvalue(), '')


class Endpoint(unittest.TestCase):
    def test_request_ends_after_silence(self):
        import numpy as np
        from listen import FRAME, Endpoint
        loud = (np.ones(FRAME) * 3000).astype(np.int16)
        quiet = np.zeros(FRAME, dtype=np.int16)
        e = Endpoint(floor=100, silence=0.4, max_seconds=30)
        self.assertFalse(any(e.push(loud) for _ in range(10)))
        ended = [e.push(quiet) for _ in range(5)]
        self.assertTrue(ended[-1])
        self.assertTrue(e.heard)

    def test_nothing_said_gives_up(self):
        import numpy as np
        from listen import FRAME, Endpoint
        e = Endpoint(floor=100, silence=1, max_seconds=30, start_wait=0.8)
        quiet = np.zeros(FRAME, dtype=np.int16)
        self.assertTrue([e.push(quiet) for _ in range(10)][-1])
        self.assertFalse(e.heard)


class SpeakPort(unittest.TestCase):
    def test_only_local_scripts_can_make_it_speak(self):
        import socket
        import urllib.error
        import urllib.request
        import parrot
        with socket.socket() as sk:
            sk.bind(('127.0.0.1', 0))
            port = sk.getsockname()[1]
        heard = []

        class Fake:
            cfg = {'port': port}

            def speak_for_captain(self, text, summarize):
                heard.append((text, summarize))
        server = parrot.serve(Fake())
        try:
            def post(headers):
                req = urllib.request.Request(f'http://127.0.0.1:{port}/speak', data=json.dumps({'text': 'hi', 'summarize': True}).encode(),
                                             headers={'Content-Type': 'application/json', **headers}, method='POST')
                try:
                    return urllib.request.urlopen(req, timeout=5).status
                except urllib.error.HTTPError as e:
                    return e.code
            self.assertEqual(post({}), 204)
            self.assertEqual(post({'Origin': 'https://example.com'}), 403)
            import time
            time.sleep(0.2)
            self.assertEqual(heard, [('hi', True)])
        finally:
            server.shutdown()


if __name__ == '__main__':
    unittest.main()
