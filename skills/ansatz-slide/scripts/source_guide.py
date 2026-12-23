#!/usr/bin/env python3
"""Project author-selected source pixels into editable page annotations.

CLI: python scripts/source_guide.py guide.json -o fragment.json
Input: src, source_size [w,h], crop [left,top,right,bottom] in source
pixel-edge coordinates (optional; inward crop only), frame [x,y,w,h],
annotations [{anchor:[source_x,source_y], text, label:[x,y,w,h],
start:[page_x,page_y], arrow:true}]. Label and start are author positioned.
Optional id, color, font_size, font_family apply to this fragment.
Merge returned elements/allowedOverlaps into a page; use distinct ids when
reusing a source. Does not infer meaning, route lines or approve legibility.

The existing native writer ignores fit when crop is present. We therefore
materialize centered contain bounds and emit crop+fill at those bounds.
Source bytes are unchanged; only native crop/placement and overlays are made.
"""
import argparse
import html
import json
import math
from pathlib import Path


def vector(value, count, name):
    if not isinstance(value, (list, tuple)) or len(value) != count or any(
        isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v)
        for v in value
    ):
        raise ValueError(f'{name} must contain {count} finite numbers')
    return list(value)


def placement(source_size, crop, frame):
    sw, sh = vector(source_size, 2, 'source_size')
    x, y, fw, fh = vector(frame, 4, 'frame')
    if min(sw, sh, fw, fh) <= 0:
        raise ValueError('source and frame dimensions must be positive')
    l, t, r, b = vector(crop if crop is not None else [0, 0, sw, sh], 4, 'crop')
    if not (0 <= l < r <= sw and 0 <= t < b <= sh):
        raise ValueError('crop must be a nonempty rectangle within the source')
    scale = min(fw / (r-l), fh / (b-t))
    bounds = [x + (fw-(r-l)*scale)/2, y + (fh-(b-t)*scale)/2,
              (r-l)*scale, (b-t)*scale]
    return bounds, scale, [l, t, r, b]


def project(anchor, bounds, scale, crop):
    ax, ay = vector(anchor, 2, 'anchor')
    l, t, r, b = crop
    if not (l <= ax <= r and t <= ay <= b):
        raise ValueError(f'anchor {anchor} lies outside crop {crop}')
    return [bounds[0] + (ax-l)*scale, bounds[1] + (ay-t)*scale]


def compose(spec):
    bounds, scale, crop = placement(spec['source_size'], spec.get('crop'), spec['frame'])
    sw, sh = spec['source_size']
    l, t, r, b = crop
    prefix = spec.get('id', 'source-guide')
    color = spec.get('color', '#185A80')
    image_id = prefix + '-image'
    elements = [dict(elementId=image_id, elementType='image', bounds=bounds,
                     src=spec['src'], fit={'mode': 'fill'},
                     crop={'left': l/sw, 'top': t/sh, 'right': 1-r/sw, 'bottom': 1-b/sh})]
    overlaps = []
    for i, item in enumerate(spec['annotations'], 1):
        end = project(item['anchor'], bounds, scale, crop)
        start = vector(item['start'], 2, 'start')
        label = vector(item['label'], 4, 'label')
        if min(label[2:]) <= 0:
            raise ValueError('label dimensions must be positive')
        if not isinstance(item['text'], str) or not item['text'].strip():
            raise ValueError('author label text is required')
        if start == end:
            raise ValueError('line start and anchor must differ')
        # Positive bounds also represent exactly horizontal/vertical native lines.
        x, y = min(start[0], end[0]), min(start[1], end[1])
        w, h = max(abs(end[0]-start[0]), 1), max(abs(end[1]-start[1]), 1)
        line_id, label_id = f'{prefix}-{i}-line', f'{prefix}-{i}-label'
        points = ' '.join(f'{p[0]-x},{p[1]-y}' for p in [start, end])
        elements += [dict(elementId=line_id, elementType='line', bounds=[x,y,w,h],
                          viewBox=[w,h], points=points, curve='sharp',
                          arrow=[None, 'arrow' if item.get('arrow', True) else None],
                          border={'style':'solid', 'width':2, 'color':color}),
                     dict(elementId=label_id, elementType='text', bounds=label,
                          content={'text':html.escape(item['text']), 'fontSize':spec.get('font_size',20),
                                   'fontFamily':spec.get('font_family','Arial'), 'color':color})]
        overlaps.append({'elements':[image_id,line_id],
                         'reason':'Author-selected source anchor; native guide intentionally overlays source.'})
    return {'elements':elements, 'allowedOverlaps':overlaps}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('input', type=Path)
    parser.add_argument('-o', '--output', type=Path, required=True)
    args = parser.parse_args()
    try:
        result = compose(json.loads(args.input.read_text()))
    except (ValueError, KeyError, TypeError) as exc:
        parser.error(str(exc))
    args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2)+'\n')


if __name__ == '__main__':
    main()
