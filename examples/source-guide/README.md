# Editable guides bound to source pixels

This synthetic geometry example tests placement, not scientific storytelling or a recommended slide layout. No private or paper assets are included.

```sh
python3 skills/ansatz-slide/scripts/source_guide.py examples/source-guide/guide.json -o /tmp/fragment.json
python3 skills/ansatz-slide/scripts/ansatz_slide.py export examples/source-guide/pptx.yaml -o /tmp/source-guide.pptx
```

`guide.json` identifies author-selected source pixel anchors, a crop rectangle and a page frame. The helper generates editable image/line/text elements in `fragment.json`; `guide.page.yaml` shows their integration into the existing native exporter. Edit labels and their page positions independently. Changing the crop or target frame recalculates image placement and arrow endpoints together.

The image remains a source asset; the helper does not infer scientific meaning, route lines, avoid text collisions or validate aesthetics. Only inward rectangular crop without rotation is supported. It materializes contain placement before emitting crop+fill because this exporter ignores fit when crop is supplied. Tests check geometry; actual rendering was also inspected with LibreOffice.
