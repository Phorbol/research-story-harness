import json
from pathlib import Path
import sys
import tempfile
import unittest

from PIL import Image

scripts = Path(__file__).resolve().parents[1] / 'skills/ansatz-slide/scripts'
sys.path.insert(0, str(scripts))
import evidence_asset
sys.path.pop(0)
sys.path.insert(0, str(scripts.parent / 'python'))
from ansatz_slide.validation import validate_project, ValidationError
sys.path.pop(0)


class EvidenceAssetTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        source = Image.new('RGB', (12, 8))
        source.putdata([(x * 20, y * 30, 100) for y in range(8) for x in range(12)])
        source.save(self.root / 'input.png')
        self.spec = dict(src='input.png', caption='Figure 2 <caption>', locator='p. 4, Fig. 2b',
                         claim='Author-selected trend', read_action='Read legend and compare the two curves',
                         crop=[2, 1, 10, 5], frame=[10, 20, 200, 200])

    def build(self):
        return evidence_asset.build(self.spec, self.root / 'out', self.root)

    def test_out_of_bounds_rejected_before_output(self):
        self.spec['crop'] = [2, 1, 13, 5]
        with self.assertRaisesRegex(ValueError, 'within the source'):
            self.build()
        self.assertFalse((self.root / 'out').exists())

    def test_cut_or_excluded_required_region_blocks_fragment_but_keeps_review(self):
        self.spec['must_keep'] = [dict(label='axis', bounds=[1, 1, 5, 5]),
                                  dict(label='identity', bounds=[10, 6, 12, 8])]
        review = self.build()
        self.assertEqual(review['status'], 'blocked')
        self.assertEqual(review['excluded_must_keep'], ['axis', 'identity'])
        self.assertFalse((self.root / 'out/fragment.json').exists())
        self.assertFalse((self.root / 'out/page.page.yaml').exists())
        self.assertIsNone(review['page'])
        mapping = json.loads((self.root / 'out/source-map-entry.json').read_text())
        self.assertIsNone(mapping['page'])
        self.assertTrue((self.root / 'out/review.html').exists())

    def test_pixels_and_fragment_share_crop_with_undistorted_bounds(self):
        self.spec['must_keep'] = [dict(label='legend', bounds=[2, 1, 4, 3])]
        review = self.build()
        self.assertEqual(review['status'], 'pending_review')
        fragment = json.loads((self.root / 'out/fragment.json').read_text())
        element = fragment['elements'][0]
        self.assertEqual(element['bounds'], [10, 70, 200, 100])
        self.assertEqual(element['fit'], {'mode': 'contain'})
        with Image.open(Path(review['project_root']) / element['src']) as crop, Image.open(self.root / 'input.png') as source:
            expected = source.convert('RGBA').crop(self.spec['crop'])
            self.assertEqual(crop.size, (8, 4))
            self.assertEqual(crop.tobytes(), expected.tobytes())
        page = (self.root / 'out/review.html').read_text()
        self.assertIn('Figure 2 &lt;caption&gt;', page)
        self.assertIn(self.spec['claim'], page)
        self.assertIn(self.spec['read_action'], page)
        self.assertEqual(review['source_path'], str((self.root / 'input.png').resolve()))

    def test_no_crop_preserves_full_image(self):
        del self.spec['crop']
        review = self.build()
        self.assertEqual(review['crop'], [0, 0, 12, 8])
        with Image.open(self.root / 'out/crop.png') as crop:
            self.assertEqual(crop.size, (12, 8))

    def test_reading_action_is_consumed_directly_and_mapping_retains_input(self):
        self.spec['reading_frame'] = [10, 230, 200, 40]
        review = self.build()
        fragment = json.loads((self.root / 'out/fragment.json').read_text())
        self.assertTrue(review['reading_guidance_on_page'])
        self.assertEqual(fragment['elements'][1]['content']['text'], self.spec['read_action'])
        mapping = json.loads((self.root / 'out/source-map-entry.json').read_text())
        self.assertEqual(mapping['claim'], self.spec['claim'])
        self.assertEqual(mapping['read_action'], self.spec['read_action'])
        self.assertEqual(mapping['asset'], str(Path(review['project_root']) / fragment['elements'][0]['src']))

    def test_native_validator_accepts_default_and_existing_project_paths(self):
        for explicit in (False, True):
            with self.subTest(explicit_project=explicit):
                output = self.root / ('embedded' if explicit else 'standalone')
                if explicit:
                    self.spec['project_root'] = '.'
                review = evidence_asset.build(self.spec, output, self.root)
                project = Path(review['project_root'])
                fragment = json.loads((output / 'fragment.json').read_text())
                page_path = output / 'page.json'
                page_path.write_text(json.dumps(fragment))
                manifest = dict(version='v2', size=[960, 540],
                                pages=[page_path.resolve().relative_to(project).as_posix()])
                self.assertEqual(validate_project(manifest, [fragment], root=project),
                                 {'ok': True, 'pageCount': 1})
                # The actual consumer rejects the previous absolute-src implementation.
                fragment['elements'][0]['src'] = str((output / 'crop.png').resolve())
                with self.assertRaisesRegex(ValidationError, 'path must be relative'):
                    validate_project(manifest, [fragment], root=project)

    def test_output_cannot_escape_project(self):
        self.spec['project_root'] = 'deck'
        with self.assertRaisesRegex(ValueError, 'inside project_root'):
            self.build()
        self.assertFalse((self.root / 'out').exists())

    def test_combined_page_is_native_valid_and_preserves_designer_content(self):
        title = dict(elementId='title', elementType='text', bounds=[10, 0, 400, 30],
                     content={'text': 'Designer title', 'fontSize': 20})
        self.spec['page'] = {'elements': [title], 'notes': 'Author notes',
                             'background': {'type': 'solid', 'color': '#ffffff'}}
        self.spec['reading_frame'] = [10, 230, 300, 50]
        review = self.build()
        page = json.loads((self.root / 'out/page.page.yaml').read_text())
        self.assertEqual(page['elements'][0], title)
        self.assertEqual(page['notes'], 'Author notes')
        self.assertEqual(len(page['elements']), 3)
        manifest = dict(version='v2', size=[960, 540], pages=['page.page.yaml'])
        self.assertTrue(validate_project(manifest, [page], root=self.root / 'out')['ok'])
        page['elements'].append(dict(title))
        with self.assertRaisesRegex(ValidationError, 'duplicate elementId'):
            validate_project(manifest, [page], root=self.root / 'out')
        mapping = json.loads((self.root / 'out/source-map-entry.json').read_text())
        self.assertEqual(mapping['page'], review['page'])

    def test_page_id_conflicts_rejected_before_writes(self):
        self.spec['reading_frame'] = [10, 230, 300, 50]
        for ids in (['evidence-asset-image'], ['title', 'title']):
            with self.subTest(ids=ids):
                self.spec['page'] = {'elements': [{'elementId': value} for value in ids]}
                with self.assertRaisesRegex(ValueError, 'duplicate elementId'):
                    self.build()
                self.assertFalse((self.root / 'out').exists())

    def test_existing_reading_text_is_only_source_for_page_review_and_map(self):
        text = dict(elementId='reading', elementType='text', bounds=[10, 230, 400, 50],
                    content={'text': 'Read the blue curve, then compare its endpoint.',
                             'fontSize': 24, 'color': '#334455'})
        self.spec.update(page={'elements': [text]}, reading_element='reading')
        del self.spec['read_action']
        review = self.build()
        page = json.loads((self.root / 'out/page.page.yaml').read_text())
        mapping = json.loads((self.root / 'out/source-map-entry.json').read_text())
        self.assertEqual(page['elements'][0], text)
        self.assertEqual(len(page['elements']), 2)
        self.assertEqual(review['read_action'], text['content']['text'])
        self.assertEqual(mapping['read_action'], text['content']['text'])
        manifest = dict(version='v2', size=[960, 540], pages=['page.page.yaml'])
        self.assertTrue(validate_project(manifest, [page], root=self.root / 'out')['ok'])

    def test_conflicting_read_action_is_rejected(self):
        self.spec.update(page={'elements': [dict(elementId='reading', elementType='text',
                         content={'text': 'Different page action'})]}, reading_element='reading')
        with self.assertRaisesRegex(ValueError, 'exactly match'):
            self.build()
        self.assertFalse((self.root / 'out').exists())

    def test_page_without_reading_consumer_is_rejected_and_asset_only_has_no_page(self):
        self.spec['page'] = {'elements': []}
        with self.assertRaisesRegex(ValueError, 'page requires'):
            self.build()
        del self.spec['page']
        review = self.build()
        self.assertEqual(review['output_mode'], 'asset-only')
        self.assertFalse((self.root / 'out/page.page.yaml').exists())
        self.assertIsNone(review['page'])

    def test_pdf_points_render_correct_page_pixels_and_preserve_units(self):
        import fitz
        with fitz.open() as document:
            document.new_page(width=100, height=80)
            page = document.new_page(width=100, height=80)
            page.draw_rect(fitz.Rect(20, 10, 60, 40), color=None, fill=(1, 0, 0))
            document.save(self.root / 'input.pdf')
        self.spec.update(src='input.pdf', page_number=2, crop=[20, 10, 60, 40],
                         must_keep=[{'label': 'red region', 'bounds': [20, 10, 60, 40]}])
        review = self.build()
        self.assertEqual(review['coordinate_units'], 'pdf_points')
        self.assertEqual(review['input_crop'], [20, 10, 60, 40])
        self.assertEqual(review['crop'], [40, 20, 120, 80])
        self.assertEqual(review['source_size'], [200, 160])
        self.assertEqual(review['must_keep'][0]['pixel_bounds'], [40, 20, 120, 80])
        with Image.open(self.root / 'out/crop.png') as crop:
            self.assertEqual(crop.size, (80, 60))
            self.assertEqual(crop.getpixel((40, 30)), (255, 0, 0, 255))
            with fitz.open(self.root / 'input.pdf') as document:
                pix = document[1].get_pixmap(matrix=fitz.Matrix(2, 2), alpha=False)
                expected = Image.frombytes('RGB', [pix.width, pix.height], pix.samples).convert('RGBA')
                self.assertEqual(crop.tobytes(), expected.crop([40, 20, 120, 80]).tobytes())

    def test_existing_outputs_refused_to_avoid_stale_fragment(self):
        self.build()
        self.spec['must_keep'] = [dict(label='axis', bounds=[0, 0, 12, 8])]
        with self.assertRaisesRegex(ValueError, 'new or empty'):
            self.build()


if __name__ == '__main__':
    unittest.main()
