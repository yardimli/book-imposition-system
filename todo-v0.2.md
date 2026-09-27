# BookCoverZone Imposition Service — v0.2 TODO

Prepared: 2026-09-28. Status: planning only. No application implementation is authorized by this document alone. All unchecked items are proposed work, not delivered features.

## Scope and comparison with v0.1

New requirements: explicit Rows × Columns selection; four named workflow styles; full English/Turkish interface; help beside every option; BookCoverZone branding and export filenames; a separate centre-cross toggle.

Expanded requirements: per-edge PDF bleed detection and selection, duplex orientation controls, layout explanations and workflow-specific previews. Per-edge bleed and optional saddle stitch were already on the roadmap but were not implemented. Existing cut-and-stack behavior must be mapped to the new workflow definitions before replacing it.

Retain: interior-only PDFs in single-page reading order; responsive Tailwind UI; original-size vector composition and input color preservation; exact sheet dimensions; Fiery operator settings; username/password authentication; private storage; explicit project deletion; saved exports and reproducible job snapshots. Cream/white stock remains job metadata unless a separate printer integration is approved.

## 1. Resolve workflow definitions before engine implementation

- [ ] Produce numbered front/back diagrams and physical cut/stack instructions for each workflow; confirm these before writing page-order logic.
- [ ] **Sequential Cut & Stack:** define the sequence that yields one ordered book block after cutting and combining grid positions. Confirm pile order, sheet stacking direction, batch boundaries and handling of multiple requested copies. Do not assume row-by-row placement produces this result.
- [ ] **Multi-Up Cut & Stack:** confirm whether the intended output is multiple complete identical books, multiple sections of one book, or another arrangement. Specify how each grid position/group and stack depth contributes to each finished block. This distinction cannot safely be inferred from the name alone.
- [ ] Clarify “padding odd total pages with a blank sheet.” Proposed behavior: insert one blank PDF page as the last leaf's reverse, then add only the additional blank positions required by the grid/batch. A whole blank physical sheet adds two sides and is a different operation.
- [ ] **Saddle Stitch:** confirm maximum pages per signature, whether signatures are separate booklets or gathered into one book, final partial-signature behavior, and reading/binding direction. The requested grid is one row × two columns, duplex, with each signature padded to a multiple of four.
- [ ] **Step & Repeat:** confirm that the user chooses one source page from the uploaded PDF and repeats it on a single-sided grid. Decide whether the output is one repeated sheet or a specified number of identical sheets; do not silently repeat every source page.
- [ ] Define Rows as top-to-bottom and Columns as left-to-right in the front-sheet view. Define trim orientation separately from grid dimensions.
- [ ] Confirm the requested Long-Edge = upright/0° and Short-Edge = inverted/180° back-orientation convention using physical examples. Specify whether these angles are relative to the front placement after source/page rotation normalization.
- [ ] Distinguish physical sheet duplex flip from the book's binding side. Binding side also determines inside/outside bleed; it must not be inferred solely from the duplex toggle.
- [ ] Set initial defaults for workflow, grid, language and centre-cross state. Proposed centre cross default: off for migrated projects, user-selectable for new jobs.

## 2. Frontend workflow and grid controls

- [ ] Add a clearly labeled workflow selector with the four requested names and short descriptions.
- [ ] Add editable Rows and Columns fields with valid integer ranges and a visible diagram. Retain automatic fit as an optional suggestion; manual values must not be silently replaced.
- [ ] Show the page orientation used within cells and allow a supported orientation choice. Avoid silently switching a requested 2 × 2 layout into three stacked pages.
- [ ] Lock saddle stitch to 1 × 2 and duplex, explaining why. Hide or disable controls that do not apply to the selected workflow.
- [ ] Show a source-page selector and single-sided status for Step & Repeat; disable duplex-only settings there.
- [ ] Expose confirmed signature, batch, copies and block-count controls only where relevant. Explain application-expanded copies versus Fiery print quantity.
- [ ] Display pages per side, physical sheets, signatures/blocks, and blank page/position counts with unambiguous labels.
- [ ] Mark previews as out of date after settings change; distinguish the current plan from a previously generated PDF and its download.
- [ ] Maintain responsive Tailwind layouts, usable phone controls, keyboard navigation and accessible labels.

## 3. Layout engine and page sequencing

- [ ] Introduce versioned workflow-specific settings and validators; enforce the same constraints in the API and UI.
- [ ] Separate source-page assignment, physical front/back placement, page orientation, bleed clipping and mark generation so they can be verified independently.
- [ ] Validate the exact requested grid at 100% scale. Never shrink, crop away required content or drop cells to force a fit.
- [ ] Report required versus available width/height, identifying contributions from trim, each bleed edge, gutters, margins, marks and alignment offsets.
- [ ] Suggest feasible alternatives without applying them automatically: rotate pages, change the sheet, change the grid, or revise optional marks/spacing.
- [ ] Review the fixed 6 mm all-edge mark reservation. Calculate clearance from actual selected mark geometry; keep any proposed side-only marks or shorter mark lengths as explicit options, not hidden changes.
- [ ] Implement Sequential Cut & Stack according to the approved sequence, including odd pages, incomplete stacks, batches and copies.
- [ ] Implement Multi-Up Cut & Stack according to the approved block distribution; keep copy boundaries and partial blocks distinct.
- [ ] Implement saddle-stitch page pairing, front/back sides, nested-sheet order and per-signature padding. Save explicit signature boundaries.
- [ ] Decide whether saddle-stitch creep is in v0.2. If deferred, state that no thickness compensation is applied; if included, add paper-caliper inputs and validate safe content displacement.
- [ ] Implement Step & Repeat from the selected source page with no generated back sides or booklet padding.
- [ ] Keep a traceable map from each output position to source page, copy, batch, block, signature and blank reason.
- [ ] Preserve source color resources, fonts, vectors and output intents where supported. Do not silently convert grayscale/color based on paper stock.

## 4. Duplex positioning and binding controls

- [ ] Add the requested Long-Edge / Short-Edge control with clear upright/inverted back illustrations and help text.
- [ ] Apply approved 0°/180° back orientation together with the required back-cell position mapping. Rotation alone must not replace duplex registration logic or mirror the artwork.
- [ ] Handle portrait/landscape sheets, rotated source pages and rotated placements consistently.
- [ ] Preserve adjustable back-side X/Y calibration offsets and include their effect in fit checks.
- [ ] Save binding direction, flip convention, rotations and offsets in each export snapshot and operator instructions.
- [ ] Extend the duplex calibration PDF with numbered positions, arrows and the new orientation convention.
- [ ] Validate every duplex workflow by flipping physical proof sheets using the stated Fiery setting.

## 5. Per-edge bleed from the supplied PDF

- [ ] Add independent enable/value controls for Top, Bottom, Outside and Inside bleed. Support Inside = 0 without discarding usable bleed on the other three edges.
- [ ] Read explicit TrimBox, BleedBox and MediaBox values per page. Identify fallback boxes and missing or inconsistent metadata rather than presenting them as certain detection.
- [ ] Calculate available and declared bleed independently on all four edges, respecting source rotation and UserUnit.
- [ ] Map logical Inside/Outside to left/right using source-page parity, the approved binding direction and first-page-side setting. Keep that mapping when pages move around an imposed sheet.
- [ ] Provide physical Left/Right handling where a book's Inside/Outside distinction does not apply, such as Step & Repeat.
- [ ] Offer automatic detection and manual overrides, displaying detected values and any pages with insufficient bleed.
- [ ] Define how automatic mode handles variation between pages; show the limiting values instead of guessing or extending artwork.
- [ ] Use the bleed already present in the source PDF. Do not add it a second time, enlarge the trim, stretch content or fabricate missing edge artwork.
- [ ] Check selected bleed against each page's available bounds, and clip placement appropriately so neighboring cells cannot receive unintended artwork.
- [ ] Explain that PDF boxes describe declared space; they do not prove artwork actually fills that space.
- [ ] Preview trim and selected bleed boundaries and explain any resulting grid-fit failure.

## 6. Centre registration cross

- [ ] Add a distinct “Centre cross” on/off toggle, independent of existing corner registration crosses and crop marks.
- [ ] Draw a vector cross at exactly sheet width ÷ 2 and sheet height ÷ 2 in normalized output sheet coordinates, on both sides of every duplex sheet.
- [ ] Keep the centre target fixed in sheet coordinates when page artwork receives back-side calibration offsets; document this behavior. If a target intended to follow artwork is needed, define it as a separate option.
- [ ] For single-sided Step & Repeat, draw the cross on the sole printed side when enabled.
- [ ] Define line length, stroke and print color; choose a suitable grayscale-compatible default and document any registration-color policy.
- [ ] Show the cross in previews and warn if it overlaps page content or lies in a finished trim area. Do not silently move it away from the centre.
- [ ] Verify identical front/back coordinates mathematically. Explain that physical overlap still depends on printer registration and calibration.

## 7. Help beside every option

- [ ] Inventory every configurable field, selector and toggle, including dimensions, stock, workflows, bleed edges, marks, flip, grid, copies, batches and signature controls.
- [ ] Add a question-mark help button beside each option with a short explanation, units where relevant, and its effect on the output.
- [ ] Include concise examples for confusing options, especially cut-and-stack modes, inside/outside bleed and duplex flip.
- [ ] Make help available by click/tap and keyboard; support Escape dismissal and screen readers. Do not rely only on hover.
- [ ] Explain disabled choices and validation failures near the relevant field.

## 8. English and Turkish throughout the system

- [ ] Add an English / Türkçe language selector accessible on the login page and within the workspace; persist the choice.
- [ ] Move UI strings into translation resources rather than embedding text in components.
- [ ] Translate all screens, help, validation, authentication errors, job statuses, empty states, dialogs, preview labels and operator instructions.
- [ ] Have backend errors/warnings expose stable codes and parameters so the frontend can translate them; retain useful private diagnostic logs.
- [ ] Localize user-facing calibration/instruction PDFs and reports where generated. Keep machine-readable manifest keys and workflow IDs stable.
- [ ] Save the language used for generated human-readable job artifacts so redownloads remain unchanged.
- [ ] Support Turkish characters in book names and PDF text, UTF-8 downloads and locale-appropriate number/date display. Accept and validate decimal input without unit or precision changes.
- [ ] Review Turkish print terminology, text overflow and screen-reader language attributes. Do not translate the user's book content or project title automatically.

## 9. Branding and exported filenames

- [ ] Rename the displayed product to **BookCoverZone Imposition Service** on login, headers, browser title, help, API metadata and operator documents.
- [ ] Update service descriptions, deployment documentation and local launcher messages. Keep existing service unit IDs and URLs unless an explicit migration is planned; changing a display name must not break installations.
- [ ] Download imposed PDFs as `<BookName>_BookCoverZone_IMPOSITION.pdf`.
- [ ] Use the project/book title, removing a trailing `.pdf` only when deriving the initial title from the source filename. Preserve Turkish characters and normal spaces.
- [ ] Sanitize separators, control characters, unsafe header characters and excessively long names; use a defined fallback if the sanitized title is empty.
- [ ] Keep stored files addressed by immutable job IDs so equal book names cannot overwrite another export.
- [ ] Save the export title/filename with the job snapshot so later project renaming does not silently rename historical downloads. Keep the exact requested suffix without an added timestamp.
- [ ] Define separate filenames for manifests and calibration PDFs; do not mislabel them as production impositions.

## 10. Persistence, migration, security and deployment

- [ ] Migrate existing projects to versioned settings without changing or deleting stored source PDFs or completed exports.
- [ ] Map v0.1 cut-and-stack settings to the approved v0.2 workflow only after confirming equivalent ordering; preserve old settings for historical jobs.
- [ ] Record new workflow/grid/bleed/centre-cross/language settings, source hash and engine version in immutable manifests.
- [ ] Preserve authentication, CSRF checks, private storage, parser isolation/time limits and active-content checks for every new code path.
- [ ] Bound rows, columns, copies, signatures, total output pages and job complexity before allocating large plans.
- [ ] Update Ubuntu instructions with the verified `/opt/folio/.python` installation path, deployment ownership, `folio` service account, private `.env`, and gateway publishing checks.
- [ ] Prepare backup, migration and rollback instructions; deploy UI/API/worker changes together and verify compatible settings versions.

## 11. Acceptance tests and release gate

- [ ] Independently reconstruct page order after simulated cutting/stacking for both cut-and-stack workflows; test multiple copies, partial batches and each approved grid.
- [ ] Fold and read numbered saddle-stitch examples with 4, 8 and 12 pages; test odd source counts, signature boundaries and final padding.
- [ ] Verify Step & Repeat repeats exactly the chosen page, emits only front sides, and respects requested sheet quantity.
- [ ] Verify front/back position and head direction for both flip settings, sheet orientations, page rotations and calibration offsets.
- [ ] Test asymmetric/no-inside bleed, recto/verso mapping, missing PDF boxes, rotated pages and mixed available bleed.
- [ ] Regression-test the reported 130.18 × 204.96 mm pages on 285 × 420, 300 × 430 and 300 × 450 mm sheets. Show why a 2 × 2 grid fits or fails under the actual bleed/mark settings.
- [ ] Confirm centre targets occupy identical PDF coordinates on fronts/backs, including odd/even grids and enabled calibration offsets.
- [ ] Verify sheet dimensions, clipping, vector content, output page counts and safe downloads after every workflow.
- [ ] Check English/Turkish completeness, mobile layouts, keyboard help access, Turkish filenames and API error translations.
- [ ] Verify old projects and saved exports remain readable; new settings do not mutate existing jobs.
- [ ] Run authenticated upload → configure → generate → preview → download tests through Apache/PHP on Ubuntu.
- [ ] Physically print, cut/fold and assemble numbered proofs on the actual Fiery/Xerox workflow before production acceptance.

## Separate production work still pending

PDF/X-1a / PDF/X-3 conversion and independent compliance validation remain unfinished v0.1 roadmap items. Do not label v0.2 exports as PDF/X without completing that work. Confirm whether certified legacy PDF/X is a release blocker; it is not implicitly delivered by the workflow additions above.

Other retained backlog items include backup/restore testing, full live-host security assessment, richer source replacement/versioning and printer preset management. They remain separate unless explicitly included in v0.2.

## Suggested implementation order — after coding is authorized

1. Confirm page-order examples and the open workflow decisions.
2. Version settings and plan migrations; define independent ordering/geometry tests.
3. Implement grid fit, per-edge bleed and duplex geometry.
4. Implement each workflow and centre-cross generation.
5. Build workflow UI, fit explanations, help, translations and branding.
6. Complete migration, Ubuntu checks and physical print acceptance.
