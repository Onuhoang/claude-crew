"""python -m unittest discover inbox"""
import os
import sys
import tempfile
import threading
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import inbox_note  # noqa: E402
import inbox_read  # noqa: E402


class InboxTest(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.path = os.path.join(self.dir.name, 'sub', 'inbox.md')

    def tearDown(self):
        self.dir.cleanup()

    def test_notes_land_above_the_marker_in_order(self):
        inbox_note.add('Chat A', 'first', self.path)
        inbox_note.add('Chat B', 'second', self.path)
        with open(self.path, encoding='utf-8') as f:
            text = f.read()
        self.assertLess(text.index('first'), text.index('second'))
        self.assertLess(text.index('second'), text.index(inbox_note.MARK))

    def test_note_text_is_one_line(self):
        inbox_note.add('Chat\nA', 'two\nlines  here', self.path)
        self.assertEqual(len(inbox_read.notes(self.path)), 1)
        self.assertIn('two lines here', inbox_read.notes(self.path)[0])

    def test_read_returns_only_new_notes(self):
        inbox_note.add('A', 'one', self.path)
        self.assertEqual(len(inbox_read.unread(self.path)), 1)
        self.assertEqual(inbox_read.unread(self.path), [])
        inbox_note.add('B', 'two', self.path)
        new = inbox_read.unread(self.path)
        self.assertEqual(len(new), 1)
        self.assertIn('two', new[0])

    def test_peek_marks_nothing(self):
        inbox_note.add('A', 'one', self.path)
        inbox_read.unread(self.path, mark=False)
        self.assertEqual(len(inbox_read.unread(self.path)), 1)

    def test_parallel_writers_lose_nothing(self):
        threads = [threading.Thread(target=inbox_note.add, args=(f'C{i}', f'note {i}', self.path)) for i in range(20)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        self.assertEqual(len(inbox_read.notes(self.path)), 20)

    def test_env_var_picks_the_file(self):
        os.environ['HEADMASTER_INBOX'] = self.path
        try:
            self.assertEqual(inbox_note.inbox_path(), self.path)
        finally:
            del os.environ['HEADMASTER_INBOX']


if __name__ == '__main__':
    unittest.main()
