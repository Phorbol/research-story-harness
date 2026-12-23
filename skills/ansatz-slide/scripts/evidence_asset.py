#!/usr/bin/env python3
"""Make a source-bound image crop and a reviewable native-page fragment.

Usage: python scripts/evidence_asset.py input.json -o NEW_OUTPUT_DIRECTORY
Requires Pillow and, for PDF input, PyMuPDF (pip install Pillow PyMuPDF).
Input fields: src (local raster or PDF path, relative to input JSON), caption,
locator, claim, read_action (nonempty author-written strings), frame [x,y,w,h].
Optional: crop [left,top,right,bottom] in integer source pixel-edge coordinates
(omitted means full image), must_keep [{label, bounds:[l,t,r,b]}], source_url,
page_context (full-page context text or structured metadata), id.
PDF input requires page_number (1-based); dpi defaults to 144. PDF crop and
must_keep bounds use points in the rendered page's top-left coordinate system
(page.rect, including rotation), not raster pixels. Edges round outward to
pixels. review.json retains input coordinates/units and actual pixel crop.
Optional page supplies existing native page fields/elements (non-evidence
content). page.page.yaml directly combines them with generated evidence and
reading text; duplicate element IDs are rejected. Blocked reviews emit neither
the native page nor the fragment; only review materials remain available.
Optional reading_frame [x,y,w,h] adds read_action as native text in the same
fragment; font_size/font_family default to 20/Arial. Alternatively reading_element
names an existing text element in page: its content.text is the sole read_action,
with its style preserved and no duplicate text. Independent read_action may be
omitted in this mode; if supplied it must match exactly. reading_element and
reading_frame are mutually exclusive. Providing page requires one of them.
Without page or reading_frame, output is asset-only (no page.page.yaml) and
reading guidance is review-only. source-map-entry.json
records this input directly for downstream mapping, without reverse inference.
Optional project_root is resolved relative to input JSON. Output must be inside
that project. Fragment image paths are project-relative: without project_root,
the output directory is the project and src is crop.png. To embed the fragment
in an existing deck, pass its project_root and keep output under that root.

The review HTML shows the source with the crop boundary next to actual crop
pixels, together with caption, locator, claim and reading action. Read that
preview before using fragment.json in an existing native page. review.json
remains pending_review: this tool neither understands scientific meaning nor
approves a composition. Explicit must_keep regions are author judgments;
cutting any of them produces a blocked review and NO fragment. No regions
are inferred. Keep full-page context when a figure alone loses its meaning.
Outputs use lossless PNG snapshots, preserve aspect ratio, and never upscale
or resize crop pixels. Source coordinates refer to stored raster pixels (not
EXIF display orientation). Nonempty output directories are refused to avoid
stale fragments. This is not a slide exporter.
"""
import argparse
import html
import json
import math
from pathlib import Path

from PIL import Image, ImageDraw
import source_guide as _guide


def rectangle(value, size, name, integer=True):
    rect = _guide.vector(value, 4, name)
    if integer and any(int(v) != v for v in rect):
        raise ValueError(f'{name} must use integer pixel edges')
    _guide.placement(size, rect, [0, 0, 1, 1])
    return [int(v) for v in rect] if integer else rect


def build(spec, output, base=Path('.')):
    """Return review metadata; blocked selections still get an inspectable preview."""
    spec = dict(spec)
    reading_element = spec.get('reading_element')
    if reading_element is not None and spec.get('reading_frame') is not None:
        raise ValueError('reading_element and reading_frame are mutually exclusive')
    if 'page' in spec and reading_element is None and spec.get('reading_frame') is None:
        raise ValueError('page requires reading_element or reading_frame to consume read_action')
    if reading_element is not None:
        matches = [item for item in spec.get('page', {}).get('elements', [])
                   if item.get('elementId') == reading_element]
        if len(matches) != 1 or matches[0].get('elementType') != 'text':
            raise ValueError('reading_element must identify exactly one existing page text element')
        text = matches[0].get('content', {}).get('text')
        if not isinstance(text, str) or not text.strip():
            raise ValueError('reading_element content.text must be nonempty text')
        if 'read_action' in spec and spec['read_action'] != text:
            raise ValueError('read_action must exactly match reading_element content.text')
        spec['read_action'] = text
    makes_page = reading_element is not None or spec.get('reading_frame') is not None
    for field in ('src', 'caption', 'locator', 'claim', 'read_action'):
        if not isinstance(spec.get(field), str) or not spec[field].strip():
            raise ValueError(f'{field} is required and must be nonempty text')
    source = (Path(base) / spec['src']).resolve(strict=True)
    pdf = source.suffix.lower() == '.pdf'
    dpi = spec.get('dpi', 144)
    if pdf:
        import fitz
        if type(spec.get('page_number')) is not int or spec['page_number'] < 1:
            raise ValueError('PDF requires page_number as a 1-based integer')
        if not isinstance(dpi, (int, float)) or isinstance(dpi, bool) or not math.isfinite(dpi) or dpi <= 0:
            raise ValueError('dpi must be positive and finite')
        with fitz.open(source) as document:
            if spec['page_number'] > len(document):
                raise ValueError('page_number exceeds PDF page count')
            pdf_page = document[spec['page_number'] - 1]
            input_size = [pdf_page.rect.width, pdf_page.rect.height]
            pix = pdf_page.get_pixmap(matrix=fitz.Matrix(dpi/72, dpi/72), alpha=False)
            original = Image.frombytes('RGB', [pix.width, pix.height], pix.samples).convert('RGBA')
    else:
        with Image.open(source) as opened:
            original = opened.convert('RGBA')
        input_size = list(original.size)
    size = list(original.size)
    input_crop = rectangle(spec.get('crop', [0, 0, *input_size]), input_size, 'crop', not pdf)
    def to_pixels(rect):
        if not pdf:
            return rect
        scale = dpi / 72
        return [max(0, math.floor(rect[0]*scale)), max(0, math.floor(rect[1]*scale)),
                min(size[0], math.ceil(rect[2]*scale)), min(size[1], math.ceil(rect[3]*scale))]
    crop = to_pixels(input_crop)
    bounds, _, _ = _guide.placement(size, crop, spec['frame'])
    reading_frame = spec.get('reading_frame')
    if reading_frame is not None:
        reading_frame = _guide.vector(reading_frame, 4, 'reading_frame')
        if min(reading_frame[2:]) <= 0:
            raise ValueError('reading_frame dimensions must be positive')
    blocked = []
    keep = []
    for item in spec.get('must_keep', []):
        if not isinstance(item.get('label'), str) or not item['label'].strip():
            raise ValueError('must_keep requires a nonempty label')
        rect = rectangle(item['bounds'], input_size, 'must_keep bounds', not pdf)
        keep.append({'label': item['label'], 'bounds': rect, 'pixel_bounds': to_pixels(rect)})
        if not (input_crop[0] <= rect[0] and input_crop[1] <= rect[1]
                and input_crop[2] >= rect[2] and input_crop[3] >= rect[3]):
            blocked.append(item['label'])
    page = dict(spec.get('page', {}))
    existing = list(page.get('elements', []))
    generated_ids = [spec.get('id', 'evidence-asset') + '-image']
    if reading_frame is not None:
        generated_ids.append(spec.get('id', 'evidence-asset') + '-reading')
    ids = [item['elementId'] for item in existing] + generated_ids
    if len(ids) != len(set(ids)):
        raise ValueError('duplicate elementId in page or generated evidence')
    output = Path(output).resolve()
    project_root = (Path(base) / spec['project_root']).resolve() if 'project_root' in spec else output
    try:
        asset_src = (output / 'crop.png').relative_to(project_root).as_posix()
    except ValueError:
        raise ValueError('output must be inside project_root') from None
    if output.exists() and any(output.iterdir()):
        raise ValueError('output directory must be new or empty')
    output.mkdir(parents=True, exist_ok=True)
    original.save(output / 'source.png')
    original.crop(crop).save(output / 'crop.png')
    marked = original.copy()
    draw = ImageDraw.Draw(marked)
    # Convert edge coordinates to visible pixel indices at the right/bottom edge.
    draw.rectangle([crop[0], crop[1], crop[2]-1, crop[3]-1], outline='#e63838', width=2)
    marked.save(output / 'source-marked.png')
    review = {
        'status': 'blocked' if blocked else 'pending_review',
        'source_path': str(source), 'source_size': size, 'crop': crop,
        'input_crop': input_crop, 'input_size': input_size,
        'coordinate_units': 'pdf_points' if pdf else 'pixels',
        'page_number': spec.get('page_number') if pdf else None, 'dpi': dpi if pdf else None,
        'caption': spec['caption'], 'locator': spec['locator'],
        'claim': spec['claim'], 'read_action': spec['read_action'],
        'source_url': spec.get('source_url'), 'page_context': spec.get('page_context'),
        'must_keep': keep, 'excluded_must_keep': blocked,
        'frame': spec['frame'], 'image_bounds': bounds,
        'project_root': str(project_root),
        'reading_guidance_on_page': makes_page and not blocked,
        'output_mode': 'page' if makes_page else 'asset-only',
        'reading_element': reading_element,
        'fragment': None if blocked else 'fragment.json',
    }
    fragment = {'elements': [], 'allowedOverlaps': []}
    if not blocked:
        fragment = {'elements': [{
            'elementId': spec.get('id', 'evidence-asset') + '-image',
            'elementType': 'image', 'bounds': bounds,
            'src': asset_src, 'fit': {'mode': 'contain'},
        }], 'allowedOverlaps': []}
        if reading_frame is not None:
            fragment['elements'].append({
                'elementId': spec.get('id', 'evidence-asset') + '-reading',
                'elementType': 'text', 'bounds': reading_frame,
                'content': {'text': html.escape(spec['read_action']),
                            'fontSize': spec.get('font_size', 20),
                            'fontFamily': spec.get('font_family', 'Arial'), 'color': '#222222'},
            })
        (output / 'fragment.json').write_text(json.dumps(fragment, ensure_ascii=False, indent=2) + '\n')
    if not blocked and makes_page:
        page['elements'] = existing + fragment['elements']
        (output / 'page.page.yaml').write_text(json.dumps(page, ensure_ascii=False, indent=2) + '\n')
    review['page'] = str(output / 'page.page.yaml') if makes_page and not blocked else None
    source_map = {key: review[key] for key in ('status', 'caption', 'locator', 'claim',
                  'read_action', 'crop', 'input_crop', 'coordinate_units', 'page_number', 'dpi', 'page', 'source_url', 'page_context', 'reading_guidance_on_page', 'reading_element', 'output_mode')}
    source_map.update(id=spec.get('id', 'evidence-asset'), source=str(source),
                      asset=str(output / 'crop.png'),
                      fragment=None if blocked else str(output / 'fragment.json'))
    (output / 'source-map-entry.json').write_text(json.dumps(source_map, ensure_ascii=False, indent=2) + '\n')
    (output / 'review.json').write_text(json.dumps(review, ensure_ascii=False, indent=2) + '\n')
    def esc(value):
        return html.escape(value if isinstance(value, str) else json.dumps(value, ensure_ascii=False, indent=2))
    details = ''.join(f'<dt>{esc(k)}</dt><dd><pre>{esc(review[k])}</pre></dd>' for k in (
        'status', 'source_path', 'source_size', 'crop', 'input_crop', 'coordinate_units', 'page_number', 'dpi', 'caption', 'locator',
        'claim', 'read_action', 'reading_guidance_on_page', 'output_mode', 'reading_element', 'source_url', 'page_context', 'must_keep', 'excluded_must_keep'))
    (output / 'review.html').write_text('''<!doctype html><html lang="en"><meta charset="utf-8">
<title>Evidence asset review</title><style>
body{font:16px system-ui;margin:24px;max-width:1600px}section{display:flex;gap:24px}
figure{flex:1;min-width:0;margin:0}img{width:100%;height:auto;object-fit:contain}
dt{font-weight:bold}dd{margin:0 0 16px}pre{white-space:pre-wrap;overflow-wrap:anywhere;font:inherit}
</style><h1>Evidence asset review</h1>
<p>Read the source, caption, claim and reading action together before using the fragment.
This preview does not approve scientific meaning, completeness or final-page legibility.</p>
<section><figure><figcaption>Source — red boundary marks the crop</figcaption>
<a href="source.png"><img src="source-marked.png" alt="Source with crop boundary"></a></figure>
<figure><figcaption>Actual crop pixels</figcaption><img src="crop.png" alt="Selected crop"></figure>
</section><dl>''' + details + '</dl></html>')
    return review


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('input', type=Path)
    parser.add_argument('-o', '--output', type=Path, required=True)
    args = parser.parse_args()
    try:
        result = build(json.loads(args.input.read_text()), args.output, args.input.resolve().parent)
    except (ValueError, KeyError, TypeError, OSError) as exc:
        parser.error(str(exc))
    print(f"{result['status']}: {args.output.resolve() / 'review.html'}")
    return 1 if result['status'] == 'blocked' else 0


if __name__ == '__main__':
    raise SystemExit(main())
