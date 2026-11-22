# Source and representation notes

## JPCL band edges

Source DOI: https://doi.org/10.1021/acs.jpclett.4c00425.

The supplied CSV transcribes source Table 1 (11 materials, 22 endpoints). Source main-text p. 13 describes absolute G₀W₀ edges estimated with HSE06 band-gap centers, using PBE starting points except VClO (PBE+U). The two classes use the reduction threshold −4.44 eV; all source VBM values lie below −5.67 eV. Grouping preserves source order within each class. This is an alignment criterion, not evidence of photocatalytic activity. Source: Yatong Wang, Murat Cihan Sorkun, Geert Brocks and Süleyman Er, “ML-Aided Computational Screening of 2D Materials for Photocatalytic Water Splitting,” author manuscript, Table 1 and Fig. 3(e). A source PDF is required for provenance but no image from it is redistributed by this example.

## JCTC reaction states

Source DOI: 10.1021/acs.jctc.4c00643, Supporting Information p. 4, Figure S2. The CSV transcribes all nine DFT energies relative to adsorbed CH₃OH. Carbon is gray, oxygen red, hydrogen white, platinum blue.

Source extraction is explicit: Poppler renders p. 4 with longest side 1600 px; crop `(145,155,1128,1088)` reproduces the source figure raster used for review. Structure-only crop `(0,337,983,933)` preserves the original snake layout and every arrow. Clear `(0,0,100,12)` only for the truncated old panel mark. Nine source text boxes, hard-coded in `label_boxes`, are replaced with 8 pt editable 1–9 IDs. IDs map directly to full names on the quantitative panel; atoms and arrows are not moved or reconstructed. The bounds are source-specific, and must not be applied to another PDF layout.

## Transferable implementation and boundary

A threshold partition can expose the reader's comparison while preserving all values and IDs; do not apply it where source order carries meaning. When relational arrows are baked into a structure raster, retain its complete relation layout instead of rearranging independent crops. If source labels become illegible, replacing only their blank-background regions with linked vector IDs can restore cross-panel identity without altering structures. This requires enough original resolution and verified label-only rectangles; it is not a substitute for coordinates when atomic geometry itself is unreadable.
