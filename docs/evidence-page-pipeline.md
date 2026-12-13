# Evidence inputs must actually produce the page

An evidence register is not a production pipeline if the author writes the image path, reading cue and source attribution again elsewhere. In a microscopy presentation trial, this separation produced three different defects: a whole-figure interpretation was transferred to an unsuitable single example, a crop contained three datasets while the text described two, and a rearranged table obscured the training stage associated with its test scores. The native exporter was faithfully rendering those inputs.

## The implemented boundary

[`evidence_asset.py`](../skills/ansatz-slide/scripts/evidence_asset.py) accepts a raster image or a selected PDF page, a crop, source context, the intended claim and the reading action. It produces the actual crop, a source/crop review view and native slide elements. It uses the existing slide renderer; it is not another PPTX exporter.

For direct page production, the reading action must have a visible consumer:

- `reading_frame` generates the native reading text from the supplied action.
- `reading_element` references an existing native text element and uses that element's text for the page, review and source mapping. A contradictory second copy is rejected.
- An ordinary unannotated asset can use asset-only mode. It does not produce a complete page or pretend that a reading cue is visible.

The designer retains control of composition, typography and the remaining native elements through `page`. Generated `page.page.yaml` enters the existing page-import workflow. PDF crops use PDF points; raster crops use pixels. Explicitly declared regions that would be cut or excluded prevent page generation. These regions are author-selected, not automatically inferred. Images use project-relative paths, and the generated page is checked by the real native validator.

The operating instructions, dependencies and example input are in [the production entry](../skills/ansatz-slide/reference/production/object-led-pages.md). The helper requires Pillow and, for PDFs, PyMuPDF. It does not decide whether a scientific interpretation is correct.

## What the actual trials established

The development sequence retained all first complete decks and pre-draft changes. A baseline and two successive candidates independently produced ten-slide talks from the public [cryoDRGN paper](https://www.nature.com/articles/s41592-020-01049-4). Neutral-artifact reviews found that one candidate improved the story and visual hierarchy, but a separate code audit showed only partial workflow adoption: some evidence records did not feed the page. A subsequent direct-page candidate really consumed its image inputs, yet still left its reading actions in review-only metadata. Its visual result was not preferred to the earlier candidate. Neither finding was relabeled a successful first draft.

The final visible-consumer interface was then frozen and used by another independent producer on [MeshGraphNets](https://arxiv.org/abs/2010.03409), a paper not used to debug that interface. Five evidence pages used the same text in their input, generated page, final native page and extracted PDF. Their crops were compared pixel-for-pixel with re-renderings of the declared PDF pages. First-complete and delivered PPTX files were identical. Pre-draft work still included one raster-resolution revision, one local text-frame repair and technical environment fixes; this was not a zero-rework run.

Independent source and visual review still requested revisions. In particular, an illustrative panel should not silently carry a conclusion supported by a different experiment, and performance values need the relevant region, trajectory and hardware scope. Thus the result establishes actual execution of the binding, not a general first-draft aesthetics or scientific-accuracy guarantee. Different papers and model sampling also prevent a causal estimate of quality improvement.

## Semantic feedback is a different operation

A fresh reviewer was given the preserved source selections and proposed statements without the finished slide layouts or prior review. This source-only replay recovered important distinctions between an illustrative image and separate quantitative evidence, and between reported timing components and inferred overhead. It was performed **after** the first draft and is recorded as such. Any resulting repair is a feedback-driven revision, not retrospective first-draft success.

For complex comparisons with independent review already authorized, the production workflow now puts this source-level handoff before layout: the reviewer checks support and scope; the producer updates the same inputs; visual review then checks the actual complete pages. This placement is a workflow change to evaluate prospectively, not a claim that the replay already proved better first drafts. No new universal layout, topic-specific scientific rule or automatic semantic pass was added.

## Verification scope

Fourteen targeted tests cover actual PDF rendering, coordinate conversion, crop/consumer correspondence, conflict rejection and the existing native validator. A native PPTX smoke export and actual slide rendering were also performed. These checks do not assess story, beauty or scientific validity. Published changes contain first-party code and documentation, not private decks or the trial papers' image assets.
