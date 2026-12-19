import importlib.util
import tempfile
import unittest
from pathlib import Path

example = Path(__file__).resolve().parents[1] / 'examples/manuscript-storyboard/run.py'
spec = importlib.util.spec_from_file_location('storyboard_example', example)
demo = importlib.util.module_from_spec(spec)
spec.loader.exec_module(demo)
from awh.contracts import ContractError
from awh.reading import read_path


class ReadingTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.project = demo.build(self.root)
        self.state = self.project.load()
        self.plan = self.state['entities']['plan']['Reading']

    def read(self, view='outline', **kwargs):
        return read_path(self.state, self.root, 'Reading', view, **kwargs)

    def test_actual_prose_and_order(self):
        plain = self.read('prose')
        self.assertEqual((self.root / 'reading-order.md').read_text(), '## results\n\n' + plain + '\n')
        self.assertTrue((self.root / 'entry-order.md').read_text().startswith('## results\n\n两组候选'))
        self.assertEqual(self.read('prose', through='Width'), self.state['entities']['unit']['Width']['text'])
        self.assertNotIn('TiFCl 同时符合', self.read('titles', through='Width'))
        with self.assertRaises(ContractError):
            self.project.export(self.root / 'blocked.md', final=True, order_plan='Reading')

    def test_omission_and_late_definition(self):
        self.assertEqual(self.read()['gaps'], [])
        missing = self.read(omit='Position')['gaps']
        self.assertEqual([(g['unit'], g['later']) for g in missing], [('Intersection', None)])
        self.assertEqual(self.state, self.project.load())
        rows = self.plan['paragraphs']
        rows[0], rows[1] = rows[1], rows[0]
        gaps = self.read()['gaps']
        self.assertEqual(gaps[0]['later'], 'Width')
        self.assertEqual(gaps[1]['unit'], 'Intersection')

    def test_partial_plan_never_silently_drops_a_unit(self):
        self.plan['paragraphs'].pop()
        self.project.put('plan', self.plan)
        out = self.root / 'partial.md'
        with self.assertRaisesRegex(ContractError, 'every unit'):
            self.project.export(out, order_plan='Reading')
        self.assertFalse(out.exists())

    def test_no_planning_answers_substituted_for_missing_text(self):
        self.state['entities']['unit'].pop('Position')
        with self.assertRaisesRegex(ContractError, 'Position'):
            self.read('prose')
        with self.assertRaises(ContractError):
            self.read('titles', through='Typo')

    def test_legacy_unannotated_plan_is_explicitly_untracked(self):
        del self.plan['assumed']
        for p in self.plan['paragraphs']:
            del p['reading']
        self.project.put('plan', self.plan)
        self.state = self.project.load()
        self.assertEqual(len(self.read()['untracked']), 3)
        self.assertIn('Width', self.read()['stale'])
