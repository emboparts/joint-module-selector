import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'src'))

import joint_selector as js  # noqa: E402

MODS, EXCLUDED = js.load_modules()


class TestData(unittest.TestCase):
    def test_catalogue_size(self):
        self.assertEqual(len(MODS), 142)
        self.assertEqual(EXCLUDED, 8)
        self.assertEqual(len(js.brands(MODS)), 6)

    def test_ids_unique_and_indexed(self):
        self.assertEqual([m.id for m in MODS], list(range(len(MODS))))

    def test_all_links_point_home(self):
        for m in MODS:
            self.assertTrue(m.href.startswith('https://emboparts.com/'), m.href)

    def test_attributes_are_vocabulary(self):
        for m in MODS:
            self.assertIn(m.gear, ('harmonic', 'planetary', '?'))
            self.assertIn(m.fc, ('std', 'opt', 'no', '?'))
            self.assertIn(m.brake, ('std', 'opt', 'no', '?'))


class TestSizing(unittest.TestCase):
    def test_normalise_bounds(self):
        d, c = js.normalise({'payload': -5, 'reach': 0, 'dof': 99, 'sf': 0, 'posture': 200})
        self.assertEqual(d['payload'], 0)
        self.assertGreaterEqual(d['reach'], 0.1)
        self.assertEqual(d['dof'], 7)
        self.assertGreaterEqual(d['sf'], 1)
        self.assertLessEqual(d['posture'], 90)

    def test_autoselect_all_axes_pass_or_best_effort(self):
        d, _ = js.normalise({'payload': 5, 'reach': 0.7, 'dof': 7})
        sel = js.autoselect(MODS, d)
        self.assertEqual(len(sel), 7)
        res = js.evaluate(None, sel, d)
        self.assertEqual(len(res['rows']), 7)

    def test_size_returns_seven_axes(self):
        r = js.size(MODS, {'payload': 5, 'reach': 0.7, 'dof': 7})
        self.assertEqual(len(r['axes']), 7)
        self.assertIn('worst_margin', r)
        self.assertIn('bottleneck_axis', r)
        self.assertEqual(r['library']['configurations'], 142)

    def test_status_vocabulary(self):
        r = js.size(MODS, {'payload': 6, 'reach': 0.85, 'dof': 7})
        for a in r['axes']:
            self.assertIn(a['status'], ('ok', 'tight', 'margin', 'fail'))

    def test_impossible_constraint(self):
        r = js.size(MODS, {}, {'gear': 'planetary', 'sensor': 'required'})
        self.assertIn('error', r)

    def test_deterministic(self):
        duty = {'payload': 4, 'reach': 0.63, 'dof': 7, 'posture': 90}
        a = js.size(MODS, duty)
        b = js.size(MODS, duty)
        self.assertEqual(a['axes'], b['axes'])

    def test_swaps(self):
        r = js.swaps(MODS, {'payload': 5, 'reach': 0.7, 'dof': 7}, axis=1)
        self.assertIsInstance(r['axis'], str)
        self.assertIsInstance(r['options'], list)

    def test_brand_scope(self):
        r = js.size(MODS, {'payload': 3}, {'brand': 'Crabnova'})
        self.assertNotIn('error', r)
        for a in r['axes']:
            self.assertEqual(a['module']['brand'], 'Crabnova')


if __name__ == '__main__':
    unittest.main()
