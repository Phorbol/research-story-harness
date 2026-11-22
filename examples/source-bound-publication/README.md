# Source-bound publication examples

Two first-party Matplotlib examples at 178 × 90 mm, developed through independent visual review. JPCL matches reviewed r2 and JCTC matches reviewed r3. Both received independent scientific and visual acceptance at the specified size after revision. This is a scoped project review, not journal endorsement or a zero-shot transfer result. This directory contains no paper PDFs, source raster images or generated figures.

Install `requirements.txt`; install Poppler (`pdftoppm`) for the JCTC example. Run with a legally available local copy of the cited source:

```sh
python render.py --case jpcl --source-pdf /path/to/jpcl-source.pdf --csv jpcl.csv --output /path/to/new-output
python render.py --case jctc --source-pdf /path/to/jctc-si.pdf --csv jctc.csv --output /path/to/new-output
```

The output directory must not already exist, preserving earlier renders. Output includes PDF, SVG, 300 dpi PNG, 96 dpi preview, caption, source/data snapshot and source metadata. Generated JCTC output includes a derived source raster; do not redistribute it as first-party code.

These are specific reproducible examples, not a generic paper parser. Parameters select input files and destination; layout, labels, thresholds and source crop map remain bound to the cited figures. Review those semantics before adapting to a different paper or data shape. Vector labels and curves are editable; atom coordinates are not reconstructed.

See `SOURCE-NOTES.md` for evidence and scope. No independent DFT recalculation or publication-rights determination is implied.
