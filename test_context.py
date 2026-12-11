"""Context-file producer tests; all writes use temporary home directories."""
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

ORCH = Path(__file__).resolve().parent


class ProducerTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix='context-bar-')
        self.addCleanup(self.tmp.cleanup)
        self.base = Path(self.tmp.name)
        self.ctx = self.base / '.claude/ctx'
        self.env = {**os.environ, 'HOME': str(self.base), 'HERDR_PANE_ID': 'wD:p1'}
        self.env.pop('CLAUDE_CODE_AUTO_COMPACT_WINDOW', None)

    def test_publishes_same_percentage_as_bar_in_shared_private_records(self):
        result = self.produce(CLAUDE_CONFIG_DIR=str(self.base / 'another-seat'))
        self.assertEqual(result.returncode, 0, result.stderr)
        target = self.ctx / 'test-session.json'
        record = json.loads(target.read_text())
        self.assertEqual(record['percent'], 81)
        self.assertAlmostEqual(record['raw_percent'], 67.635)
        self.assertEqual(record['tokens'], 135270)
        self.assertEqual(record, json.loads((self.ctx / 'by-pane/wD:p1.json').read_text()))
        self.assertEqual(target.stat().st_mode & 0o777, 0o600)
        self.assertIn('81%', result.stdout)
        self.assertFalse(list(self.ctx.rglob('*.tmp')))

    def produce(self, data=None, **env):
        if data is None:
            data = {'session_id': 'test-session', 'context_window': {
                'context_window_size': 200000, 'remaining_percentage': 32.365},
                'cost': {'total_cost_usd': 1}}
        return subprocess.run(['node', str(ORCH / 'claude-statusline.js')],
                              input=json.dumps(data), text=True, capture_output=True,
                              env={**self.env, **env})

    def test_writer_disk_failure_keeps_rendering(self):
        (self.base / '.claude').write_text('blocked')
        r = self.produce()
        self.assertEqual(r.returncode,0)
        self.assertIn('81%',r.stdout)

    def test_writer_invalid_payload_does_not_publish(self):
        for remaining in (None, '32', -1, 101):
            r = self.produce({'session_id':'test-session','context_window':{
                'remaining_percentage':remaining, 'context_window_size':200000}})
            self.assertEqual(r.returncode,0)
            self.assertFalse(self.ctx.exists())
        self.produce({'session_id':'../escape','context_window':{
            'remaining_percentage':50, 'context_window_size':200000}})
        self.assertFalse((self.base/'.claude/escape.json').exists())

    def test_writer_without_pane_and_custom_window(self):
        self.produce(HERDR_PANE_ID='', CLAUDE_CODE_AUTO_COMPACT_WINDOW='160000')
        record=json.loads((self.ctx/'test-session.json').read_text())
        self.assertEqual(record['percent'],85)
        self.assertFalse((self.ctx/'by-pane').exists())


if __name__ == '__main__':
    unittest.main()
