import importlib.util
import unittest
from pathlib import Path

path = Path(__file__).resolve().parents[1] / 'skills/ansatz-slide/scripts/source_guide.py'
spec = importlib.util.spec_from_file_location('source_guide', path)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


class SourceGuideTest(unittest.TestCase):
    def test_asymmetric_crop_and_vertical_letterbox(self):
        bounds, scale, crop = module.placement([1200,800], [100,200,1100,600], [20,30,500,400])
        self.assertEqual(bounds, [20,130,500,200])
        self.assertEqual(module.project([600,400], bounds, scale, crop), [270,230])
        self.assertEqual(module.project([100,200], bounds, scale, crop), [20,130])
        with self.assertRaises(ValueError):
            module.project([99,400], bounds, scale, crop)

    def test_horizontal_letterbox_and_nonfinite_input(self):
        bounds, scale, crop = module.placement([100,200], None, [10,20,300,200])
        self.assertEqual(bounds, [110,20,100,200])
        self.assertEqual(module.project([100,200], bounds, scale, crop), [210,220])
        for bad in [[0,200], [float('nan'),200]]:
            with self.assertRaises(ValueError):
                module.placement(bad, None, [0,0,300,200])

    def test_native_endpoint_and_crop_are_consistent(self):
        fragment = module.compose({'src':'source.svg', 'source_size':[1200,800],
            'crop':[100,200,1100,600], 'frame':[20,30,500,400],
            'annotations':[{'anchor':[600,400], 'text':'Input <A>',
                            'label':[10,10,120,30], 'start':[270,80]}]})
        image, line, label = fragment['elements']
        self.assertEqual(image['fit'], {'mode':'fill'})
        self.assertEqual(image['crop']['top'], .25)
        end = [float(v) for v in line['points'].split()[-1].split(',')]
        self.assertEqual([line['bounds'][0]+end[0], line['bounds'][1]+end[1]], [270,230])
        self.assertEqual(label['content']['text'], 'Input &lt;A&gt;')
        self.assertEqual(line['arrow'], [None,'arrow'])


if __name__ == '__main__':
    unittest.main()
