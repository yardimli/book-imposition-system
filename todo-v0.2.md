# BookCoverZone Imposition Service — v0.2 TODO

Updated: 2026-09-28. Implementation authorized by the user and completed locally. Server deployment and physical production acceptance remain open below.

## Confirmed behavior

- [x] Multi-Up: each occupied grid position produces one complete copy of the same book. Copies means total books; the last partial group has unused blank cells.
- [x] Saddle Stitch: one booklet by default; optional pages-per-signature must be a multiple of four. Each final signature pads only to its next multiple of four.
- [x] Sequential: cut piles in front-view row-major order, preserve ascending sheet order within each pile, then combine them by batch/copy.
- [x] Odd page counts receive a blank reverse plus only the extra blank positions required by the selected workflow, rather than an unnecessary whole blank physical sheet.
- [x] Step & Repeat: select one source page and a number of identical single-sided output sheets.
- [x] Rows run top-to-bottom; columns left-to-right. Page orientation is separate from the grid.
- [x] Back artwork rotates by 0° for the upright/long binding choice and 180° for the inverted/short choice, relative to front placement. Derive the physical Fiery flip from sheet orientation and placement rotation.
- [x] Separate book binding side from duplex flip; inside/outside bleed follows source parity and first-page-side choice.
- [x] Default new projects to schema v2, sequential workflow, automatic fit, detected per-edge bleed and centre cross off. Preserve v1 geometry in existing projects until explicitly enabled.

## Backend

- [x] Versioned settings, validation and legacy engine compatibility.
- [x] Exact manual Rows × Columns; automatic capacity selection remains optional. No silent grid substitution or scaling.
- [x] Four workflow engines with immutable page/copy/batch/block/signature provenance and explicit blank reasons.
- [x] Physical back-cell reflection and head rotation for both flips and rotated placement; preserve calibration offsets.
- [x] Required sheet dimensions and selected fit allowances for bleed, marks, margins, gutters and offsets; explain failures and alternatives.
- [x] Actual mark clearance replaces the old fixed 6 mm reserve for v2 jobs.
- [x] Per-page, per-edge declared/available bleed from PDF boxes, normalized for rotation and UserUnit.
- [x] Independent top/bottom/inside/outside controls; inside can be zero. Step & Repeat uses left/right.
- [x] Automatic detection with zero fallback for missing explicit metadata; manual values cannot exceed existing source bounds. Never fabricate bleed artwork.
- [x] Safe clipping and conservative duplex spacing. The largest selected bleed on each axis reserves a symmetric envelope; disabling inside bleed does not always reduce the required sheet size.
- [x] Saddle pages meet at the fold; clip fold-side bleed and omit cut marks on the fold. Creep compensation is deferred and stated in instructions.
- [x] Optional fixed centre cross on every printed side: 6 mm horizontal/vertical spans, 0.25 pt grayscale-black stroke, unaffected by back offsets.
- [x] Preserve source vectors, fonts and colors; paper stock remains job metadata.
- [x] Reopen generated PDFs to verify page count and exact sheet dimensions.
- [x] Bound grids, copies, signatures, sheets and total placement count before generating large plans.
- [x] Keep authentication, CSRF, private persistence and bounded isolated PDF processing.

## Frontend

- [x] Workflow, manual/automatic grid and page orientation selectors.
- [x] Saddle locks 1 × 2 with zero gutter; optional signature size. Step & Repeat disables duplex controls and exposes source-page selection.
- [x] Workflow-aware copy/batch controls and physical sheet, blank, book and signature counts.
- [x] Required dimensions and fit allowances alongside the preview; generated-PDF preview and stale-export notice.
- [x] Numbered grid diagram, trim rectangles and conservative selected-bleed envelope; centre cross visible in diagram and generated PDF.
- [x] Front/back/through-sheet overlay uses actual job geometry. Single-sided outputs disable back/overlay.
- [x] Display the Fiery flip appropriate to the previewed export, including when current settings differ.
- [x] Accessible question-mark help for imposition settings, with click/tap, keyboard and Escape support.
- [x] Responsive Tailwind interface; tested phone viewport at 390 × 844 and desktop.
- [x] English/Türkçe selector on login and workspace, persistent choice, translated controls/help/errors/statuses and print instructions.
- [x] Unicode Turkish calibration labels with embedded fonts; numbered targets, upright arrow and exact dimensions.
- [x] Preserve user-supplied titles and book content without translation. Saved artifact language remains part of its snapshot.
- [x] Download old completed jobs from Exports even after changing settings.

## Branding, storage and deployment

- [x] Display BookCoverZone Imposition Service; update API title, browser title, launch messages and systemd descriptions. Keep existing service IDs, paths and environment variable names.
- [x] Export `<BookName>_BookCoverZone_IMPOSITION.pdf`, including Turkish characters and safe filename sanitization.
- [x] Capture book title/download filename when queuing a job; later project renaming does not change historical downloads.
- [x] Store files under immutable job IDs; calibration and manifest filenames remain distinct.
- [x] Retain sources, completed exports and legacy settings. Record settings, source/output hashes, plan and engine version in manifests.
- [x] Update dependencies and version to 0.2.0; add ReportLab for Unicode calibration output.
- [x] Update Ubuntu instructions for private `/opt/folio/.python`, existing `.venv`, `folio` account and server-side builds.
- [x] Add explicit upgrade, private backup and rollback instructions in UPGRADE-v0.2.md.
- [x] Keep source archives inaccessible through the local Apache source-root configuration.

## Verification completed locally

- [x] 72 Python tests pass, including legacy regression tests.
- [x] Independently reconstruct cut-and-stack page order and duplex head direction, multiple copies and batches.
- [x] Saddle pairing/padding tests for 4/8/12/17 pages and optional signatures.
- [x] Multi-Up complete-copy separation; Step & Repeat source page and single-sided counts.
- [x] Asymmetric/no-inside bleed and rotated source edge conversion tests.
- [x] Exact front/back centre coordinates, including offsets; final dimensions and Unicode filenames.
- [x] Regression cases for 130.18 × 204.96 mm trim on 285 × 420, 300 × 430 and 300 × 450 mm sheets. With 2.12 mm bleed, 5 mm margin and both mark types, the first two fail a manual 2 × 2 and 300 × 450 fits.
- [x] API snapshot/rename and historical download compatibility tests.
- [x] Local Apache/PHP → authenticated upload → all four worker workflows → download checks; logout restores HTTP 401 on private routes.
- [x] Browser checks for English/Turkish, help dismissal, forced saddle controls, mobile generation and preview. No browser console errors during these checks.
- [x] Rendered numbered output and Turkish calibration PDF visual checks.
- [x] TypeScript and production frontend build pass; pinned Python dependencies report no known vulnerabilities at audit time.

## Remaining release/operator acceptance

- [ ] Upload and verify this release on the actual Ubuntu server using UPGRADE-v0.2.md. Local Windows/Apache tests do not establish Linux service permissions or live-host configuration.
- [ ] Physically print, flip, cut/fold and assemble numbered proofs on the actual Fiery/Xerox controller. Verify registration, feed direction and output-stack ordering before production.
- [ ] Test backup/restore on the actual deployment and confirm operational recovery.
- [ ] Optional native Turkish prepress terminology review with the operator.

## Separate retained backlog (not delivered by v0.2)

- [ ] Certified PDF/X-1a / PDF/X-3 conversion plus independent validation. Current output remains ordinary PDF; no universal Xerox compatibility or best-quality guarantee is claimed.
- [ ] Saddle-stitch creep/paper-caliper compensation.
- [ ] More compact placement exploiting asymmetric bleed per cell (current symmetric spacing is deliberately conservative).
- [ ] Full live-host security assessment, printer presets and richer source versioning.

These pending items do not change retained exports or invent printer capabilities. Projects remain until explicitly deleted.

## UI scrolling follow-up

- [x] Remove the settings pane height cap and internal overflow; use document scrolling.
- [x] Keep the editor heading sticky and the setup/export tabs below it.
- [x] Stick short desktop previews under the heading; let tall previews scroll until their lower edge is visible before sticking.
- [x] Remove the fixed -90px tooltip offset and constrain help bubbles to the available viewport, including phone scrollbar space.
- [x] Verify TypeScript/build, desktop tall/short previews, and mobile tooltip bounds in the browser.


## Branding icon follow-up

- [x] Generate a red square book-printing icon with the imagegen skill.
- [x] Add PNG favicon and Apple touch icon links to the HTML entry point.
- [x] Replace sidebar and login branding icons with the generated project asset.
- [x] Verify the production build and browser asset loading; Vite includes the icon in local and Ubuntu builds.

- [x] Optimize the app, favicon and touch icon to a 128 × 128 PNG (6.9 KB, down from 930.9 KB); retain the original source image without loading it in the UI.


## Checkbox interaction fix

- [x] Separate help buttons from checkbox labels; explicitly associate switch and caption labels with each checkbox.
- [x] Verify all bleed, mark and first-page switches toggle both ways; saved off states persist after reload.
- [x] Verify keyboard Space, caption clicks and independent help behavior; restore QA project settings after checks.
- [x] TypeScript and production frontend build pass.

## Duplex Step & Repeat update — supersedes single-sided behavior above

- [x] Add independently selectable front/back source pages; repeat the pair across matching duplex grids.
- [x] Enable flip, back offsets and front/back overlay; validate source bounds and bleed on both selected pages.
- [x] Copies means physical sheets; emit two PDF pages per sheet with correct back rotation and cell reflection.
- [x] Update English/Turkish labels, help and saved Fiery instructions.
- [x] Preserve historical single-sided exports; flag them as outdated for new duplex generation.
- [x] Verify duplex repeat geometry, rendered page content and the browser workflow; 76 tests pass, and a two-sheet/four-PDF-page job was generated through the local Apache UI.



## Optional mark spacing and explicit layout override — engine 0.2.2

- [x] Add a fourth EN/TR print-mark switch: **Draw marks without reserving space**. Default off; enabled for v0.2 projects.
- [x] When enabled, crop marks and registration crosses reserve zero space; the same grid and positions are used as without marks. Centre cross remains fixed at sheet centre. Explicit sheet clipping draws only in-sheet portions, without enlarging the PDF.
- [x] Add **Export anyway — high risk of unusable or unexpected results** for trim mismatch, missing bleed, grid-fit and stale layout-choice failures.
- [x] Keep override per export, store it with immutable settings/plan and warnings, show high-risk status and print instructions in both languages. Restoring settings does not silently enable future overrides.
- [x] Forced layout keeps requested sheet dimensions and manual grid; content can overlap or clip. Missing bleed is clamped to available source; artwork is never scaled or invented. Auto mode falls back to at least one cell only when no valid fit exists.
- [x] Preserve PDF parsing, source-page bounds, signature constraints, resource limits, authentication and PDF/X restrictions.
- [x] Regression suite: original 76 tests pass; 8 new mark/override tests pass, including actual PDF dimensions, API/worker completion, snapshots and mandatory guards. Production frontend build passes.
- [x] Local Apache browser: tight 2×2 restored by toggle, forced PDF completed with visible warning, normal QA settings restored without carrying override forward.
- [ ] Deploy to Ubuntu and perform physical Fiery proof (not performed locally).


## Preview zoom and full-resolution opening

- [x] Add Normal and Fit width preview sizes; preserve the existing Normal appearance and fill the preview-stage content width in Fit width mode, including wide screens.
- [x] Re-render PDF.js canvases at their displayed width; keep front/back overlay aligned and preserve exported dimensions.
- [x] Open the original vector PDF in a new tab at the current sheet/side and 100% viewer zoom. Overlay opens the front page, explained in the link tooltip; overlay remains in the app.
- [x] Add English/Turkish labels, responsive controls, keyboard-accessible selected states and disabled full-resolution action before a generated PDF is available.
- [x] Production build passes; browser verified 300-to-540 px expansion, page-4 targeting for sheet-2 back, and new-tab creation without console errors. Native PDF display depends on browser PDF-viewer support.


## Separate X/Y gutters and editable trim origins — engine 0.2.3

- [x] Independent horizontal and vertical gutters; old projects fall back to the previous gutter on both axes.
- [x] Show calculated centred column-X and row-Y positions; edit coordinates to lock the current grid/orientation. Reset restores automatic centring. Changing gutters, grid count/mode or orientation resets custom positions.
- [x] Coordinates use front-sheet bottom-left origin. Row 1 is the bottom row. Back placements and crop/registration marks reflect custom positions for duplex; centre cross stays at physical sheet centre.
- [x] Validate counts, ordering, overlap and physical fit; preserve explicit high-risk geometric override. Saddle stitch retains its fixed fold geometry.
- [x] Save editable positions and X/Y gutters with projects and immutable export settings; translate controls/help to Turkish.
- [x] Exact zero-bleed examples: 135x195 on 410x285 rotated, X gutter 10/Y gutter 2 gives X=[5,210], Y=[6.5,143.5]; 135x210 on 440x285 rotated, X gutter 10/Y gutter 5 gives X=[5,225], Y=[5,145]. These positions do not reproduce Preps mixed per-row rotation, which is outside this change.
- [x] 84 regression tests and 7 new tests pass; new tests cover both examples, mirrored duplex marks, backward compatibility, override checks and PDF placement. Browser tested calculated positions and a custom-position export.


## Numbered settings tabs and visible coordinate fields

- [x] Replace the long settings form with accessible tabs: 01 Interior, 02 Paper, 03 Bleed & marks, 04 Layout, 05 Output. Keep Exports separate and show only the active settings panel. Support arrow keys, Home and End.
- [x] Show column/row coordinates directly in tab 04 instead of hiding them in a collapsed section. Group all X fields and all Y fields with explanations distinguishing coordinates from gutter widths. A 2x2 grid displays X1/X2 and Y1/Y2; field counts follow the actual grid.
- [x] Retain calculated defaults, direct editing and reset; preserve settings when switching tabs. English and Turkish labels are included.
- [x] Production build and browser checks pass: all five panels, keyboard navigation, four coordinates on 2x2, and 390px viewport with no horizontal overflow. No backend change.


## Import normalization and annotation warnings — engine 0.2.4

- [x] Normalize reversed MediaBox/CropBox/TrimBox/BleedBox coordinates for inspection and in-memory composition. Preserve uploaded bytes, artwork scale and detailed before/after box records. Reject nonfinite, zero-area and genuinely out-of-media trim; errors identify the page.
- [x] Accept annotations and static form widgets. Report counts, annotation types, affected PDF page ranges and top-level field counts. Explicitly warn that annotations are omitted, not flattened, so visible comments/highlights/form values may disappear.
- [x] Continue rejecting executable PDF actions, XFA, attachments and external-file references.
- [x] Show EN/TR import warnings prominently near the preview as well as in inspection details; persist details in project inspection.
- [x] 91 regression tests and 6 new normalization/annotation tests pass; frontend production build passes.
- [x] Both user samples pass isolated upload inspection and full composition. First: 145 input pages, 144 normalized pages, 146 output sides including odd-page padding. Second: 183 input pages, 451 Link annotations on 93 pages, 184 output sides including padding. Representative rendered outputs visually checked. Source PDFs unchanged.


## Original PDF download in step 01

- [x] Add Download original PDF under the uploaded interior in tab 01, using the existing authenticated source download endpoint and original filename. Include Turkish translation; hide the link until a project exists.


- [x] New-project print-mark defaults: Centre cross and Draw marks without reserving space ON; Crop marks and Registration crosses OFF. Existing saved settings and legacy fallback behavior preserved.

## Standard saddle stitch and generation UI - engine 0.2.5

- [x] Preserve standard booklet ordering (24/1 front, 2/23 back), with verified physical front/back pairings for both duplex flips.
- [x] Support manual 1x2 upright or 2x1 rotated saddle layouts; keep two pages per face and zero gutter at the fold. Correct fold bleed clipping and crop marks for rotated layouts.
- [x] Remove Pages per side and automatic grid selection from the editor. Use manual Rows/Columns; retain legacy API behavior for older jobs.
- [x] Add a full-page generation spinner with queue/progress feedback, cancellation and blocked background controls.
- [x] Replace the separate risky-export button with an explicit warning label. The normal Generate imposition button handles supported geometry overrides; hard validation errors remain blocked.
- [x] Include English/Turkish copy. Production build, 97 existing tests and 6 new saddle tests pass. Browser verified stacked saddle generation, overlay completion and warning-label export through the normal Generate button.

## Compact top bar and upload progress

- [x] Remove the page-heading promotional block and move New project into the responsive top bar.
- [x] Extend the full-page progress overlay to PDF uploads, including transfer progress and server inspection/opening. Keep background controls blocked until the upload/open sequence finishes; dismiss on failure and show the error.
- [x] Include Turkish translations. TypeScript/Vite production build passed; browser verified uploading from New project, the upload dialog, and transition to the newly uploaded sample book.

## PDF preview loading feedback

- [x] Show a preview-area spinner while a saved export downloads after reload or export selection; show a rendering spinner until the page canvas is ready, including page/zoom changes. Clear loading on success or failure and retain existing error messages.
- [x] English/Turkish labels included. TypeScript/Vite build passed; browser confirmed the saved preview renders after reload without console errors (the small local PDF loaded too quickly to capture its download spinner).

## Named settings templates and compact workspace

- [x] Sidebar starts with YOUR PROJECTS beneath the logo; remove PRINT WORKSPACE, Book imposition count, Print setup navigation, retention message and upload plus. Keep uploads exclusively in the top-bar New project flow; step 01 displays file details/download only.
- [x] Set editor-card horizontal margins and topbar bottom margin to 8px, including mobile.
- [x] Add Save as template with a user-supplied name and settings overview. Store independent snapshots in private SQLite; templates survive reloads, new sessions and source-project deletion. Enforce authentication, CSRF, validated settings, unique names and a 200-template cap.
- [x] New project opens an accessible native dialog with Default settings or a saved template, brief summary and expandable details, followed by Choose PDF. Preserve selection when the file chooser is cancelled. Upload inspection and progress remain active.
- [x] Apply selected template on the server as part of project creation; retain exact template dimensions/page selections and show normal validation mismatches. Auto bleed reads the new PDF. Do not reuse per-export validation overrides.
- [x] EN/TR labels, production build and all 105 backend tests passed. Browser verified save/list/upload through PHP with the selected template, 8px spacing, mobile dialog and Turkish labels.

## Live imposition distance drawing

- [x] Add a Distances / PDF preview toggle on the left of the editor heading. On mobile it opens the preview panel. Retain the current PDF page when switching back.
- [x] Draw sheet, trim outlines, maximum bleed envelopes and margin boundary using the imposition engine's geometry. List numbered measurements with one mm value each; selecting a measurement highlights its dimension arrow.
- [x] Include sheet/page dimensions, four edge-to-trim distances, margin, mark reserve, X/Y bleed allowances, every adjacent trim gap, X/Y gutters, column/row origins and back offsets. Explain conservative bleed envelopes and the back-view coordinate convention.
- [x] Debounce server geometry requests by 250ms; discard stale responses and label pending updates. Show diagnostic fit/bleed warnings without changing settings or enabling export overrides. Structural errors remain explicit.
- [x] EN/TR labels and responsive styling. Production build and focused endpoint test pass; browser verified gutter changes, measurements during invalid fit, and switching back to the rendered PDF.


- [x] Distance preview: move measurements into a single right-hand column with independent scrolling, keeping the technical drawing visible. Responsive layout and production build verified; browser confirmed aligned top edges and scrollable list.


## Unified editable Setup sidebar and header dialogs

- [x] Remove the old settings-pane, numbered tab navigation and paper-size preset selector. Move manual trim/sheet dimensions, stock, all layout controls, coordinates, bleed and marks into the scrolling distance-measurements sidebar alongside the drawing.
- [x] Dimension inputs highlight their arrows on focus; settings remain editable if the diagnostic geometry cannot fit. Keep calculated gaps in a separate disclosure, since they derive from dimensions/positions rather than independent settings.
- [x] Use actual checkboxes for boolean settings. Move help beside controls and support hover, keyboard focus and click; fixed-position portal tooltips avoid clipping in the scrollable sidebar or dialogs.
- [x] Add Interior (former 01), Output (former 05) and Exports dialogs in the editor heading. Exports button has a count badge; preserve download, manifest and restore-settings actions.
- [x] Rename the view toggle to Preview / Setup. Without a loaded generated PDF, remain in Setup. After successful generation, open Preview when the PDF is ready. Preserve warnings and the generation/download footer in both views.
- [x] Production build and browser checks pass: no old pane/preset, editable sidebar geometry, invalid-fit coordinate fields, checkboxes/help, all three dialogs, export count, generated-only Preview, empty-result fallback and mobile sizing. No backend changes.

- [x] Fix Git deployment logo omission: root-anchor /assets/ ignore so frontend/assets/bookcoverzone-icon-128.png can be committed. Keep the unused large logo ignored. Verified the small logo is now visible to Git.


## Compact Setup controls

- [x] Remove the preview toolbar, distances heading and introductory help paragraph.
- [x] Put Setup labels, help buttons and controls on compact horizontal rows; remove decorative section headings and paper captions.
- [x] Preserve settings, warnings and footer actions. Production build passed; browser verified removed elements and 32–34 px input rows.

## Load templates into existing PDF projects

- [x] Add Load template in the editor heading, with saved-template selection and settings overview before applying.
- [x] Replace current settings, preserve the uploaded PDF, project name, existing exports and UI language, reset validation override and return to Setup. Existing autosave and PDF-specific validation apply.
- [x] Add English/Turkish text and empty/loading/error states. Production build and browser apply flow verified; original QA book and 13 exports retained.

## Windowed application layout

- [x] Constrain the app to the viewport; remove document scrolling and the old sticky positioning observer.
- [x] Keep headers and generation footer visible. Scroll project list, Setup drawing/settings, PDF preview and inspection/warnings independently.
- [x] Stack internally scrolling panels on mobile; header actions scroll horizontally as needed. Keep login and dialogs scrollable.
- [x] Verified desktop and mobile document bounds equal viewport bounds, overflowing settings/PDF panels and visible footer. Production build passes.

## Compact preview information

- [x] Combine preview field hints into an inline, wrapping text flow and show summary metrics inline with 12 px icons.
- [x] Move drawing legend and explanation into a top-left help button; let the drawing use the full canvas height.
- [x] Remove page-footer so editor-footer is the bottom edge. Build and browser verified: 21 px summary, working legend tooltip and footer at viewport bottom.

- [x] Move PDF inspection & print instructions from the preview disclosure into a footer button beside Download PDF, opening an accessible scrollable dialog. Preserve inspection warnings and selected-export print instructions; add translated empty states. Build and browser open/close/content checks passed.

- [x] Style project-list with a thin dark scrollbar. Add native project tooltips with full name, source filename, page count, file size, trim/sheet dimensions and localized update time. Build and browser DOM/style checks passed.


## Template management

- [x] Add Rename/Delete actions for a selected template in Load template. Use a second HTML dialog to confirm deletion and a separate HTML rename form; return to the refreshed picker with renamed template selected.
- [x] Add authenticated, CSRF-protected PUT/DELETE template endpoints, duplicate/control-character/name-length validation, missing-ID handling and preserved settings/project snapshots.
- [x] Production build and three template API tests passed. Browser verified rename/refresh, restored QA template name and delete-confirmation cancellation; no saved template deleted during browser QA.

- [x] Remove topbar, breadcrumb and sidebar profile card. Anchor New project, compact EN/TR language picker, service status, help and logout in sidebar-bottom. Preserve mobile navigation via editor-heading. Build and desktop/mobile browser checks passed.


## Filename encoding normalization

- [x] Conservatively repair CP437-decoded UTF-8 combining accents after letters and normalize filenames to NFC. Apply on upload, project rename, existing project reads and future imposed download names.
- [x] Leave existing database names unchanged on read, preserve project IDs/PDF storage paths and original bytes. No broad encoding guesses for whole strings.
- [x] Four filename regression tests pass (known Turkish corruption, valid multilingual names, legacy reads, upload/list/download round trip); three template tests also passed.

- [x] Add compact calendar/clock sort buttons beside YOUR PROJECTS for upload date and last update. Show newest first, group by local calendar date with EN/TR date labels, and remember sort preference. Build and browser verified both modes against existing dates.


## Last-updated reflects real edits

- [x] Track saved frontend drafts so opening, reopening, switching and reloading projects do not autosave; flush actual edits before switching. Ignore UI language in the draft comparison.
- [x] Backend compares normalized names and validated settings inside a transaction; identical PUT requests preserve updated timestamps.
- [x] Eight related API regression tests and frontend build passed. Browser confirmed opening/switching/reloading preserves the timestamp, while a rename saves and updates it; QA name restored.

## One current output per project

- [x] Remove Exports/history UI. Footer Download PDF uses the latest completed PDF regardless of changed settings and appears after generation or project reopening. Keep current manifest download in inspection dialog.
- [x] Worker retains the latest usable imposed PDF and its manifest, replacing old terminal jobs/files after successful generation. Failed/cancelled attempts retain the previous good PDF; active jobs and source/calibration files are preserved. Remove obsolete 200-export limit.
- [x] Worker startup and periodic cleanup consolidate existing histories and retry locked-file removal. Pending/current-attempt metadata may coexist with the single completed output.
- [x] Five retention/API/timestamp tests and production build pass. Browser generated a replacement, verified changed footer download and persistence after reload; disk/database check confirmed one completed QA output and preserved original PDF.

## In-app job diagnostics

- [x] Add footer Job log button and an HTML dialog showing the latest attempt's status, progress, timestamped processing steps and sanitized failure details. Poll active jobs; show an explicit legacy-job notice when no detailed log was recorded.
- [x] Persist bounded job events in SQLite with cascading cleanup, expose authenticated /api/jobs/{id}/logs, and record queue/start/compose/manifest/completion, cancellation and exception details. Redact configured secrets and private paths; keep raw server logs private.
- [x] Six API/log/retention tests and production build pass. Browser verified legacy notice and new successful generation with five logged processing steps. Simulated failure tests verify exception details and redaction.

- [x] Move layout-error messages into preview-hints as inline bold text with exclamation icons, including centre-cross, validation, import and legacy notices. Preserve alert/status semantics and legacy upgrade action. Build and browser styling checks passed.


## PrintReady branding

- [x] Rename visible app/service branding and PDF producer/calibration labels to PrintReady, preserving the existing logo, favicon, service identifiers and deployment paths. New exports use _PrintReady_IMPOSITION.pdf.
- [x] Production build and 37 filename/API/workflow tests passed; verified logo asset hashes unchanged.

## Export with structural warnings

- [x] Continue export for returned PDF syntax warnings; preserve fatal open/read, page-count and sheet-size checks. Persist sanitized diagnostics in report/manifest and Job log, with an English/Turkish risk warning in both preview modes and inspection dialog.
- [x] 35 regression tests and production build passed. Attached 65-page math PDF generated 18 output pages on 285 x 441 mm sheets, preserving 12 structural warnings; geometry verified.

- [x] Let the project-name input fill the editor-title text area; remove fixed input width caps and allow the inner flex item to grow/shrink.

- [x] Remove redundant distance-warning banner above Setup diagram; retain bottom validation warnings and deduplicate repeated current/export fit messages.

- [x] Consolidate editor errors, notices, stale-preview and generation-risk messages in the yellow preview-hints section; remove standalone banner/toast/risk label and route distance errors into hints.

- [x] Remove Calculated distances list and numbered arrow prefixes. Show four sheet-margin/mark-reserve arrows and all gutter intervals when the corresponding field is focused; preserve selected measurement by name as the grid changes.

- [x] Replace fixed-size Normal preview with default Best fit: observe available stage width/height and labels, maximize the complete sheet without preview scrolling, and recalculate on panel/window changes. Retain optional Fit width.

- [x] Explain mixed-trim upload rejection with page ranges, dimensions and tolerance (EN/TR); scroll/focus editor errors into view in preview-hints, and handle upload timeout/abort.

- [x] Accept mixed trim PDFs with detailed bilingual warnings. Use largest displayed width/height as common layout envelope and centre smaller source pages without scaling; retain original upload and record source warnings in export report.
- [x] Accept passive C2PA/opening-view metadata with warnings; add upload failure dialog. Verified both supplied PDFs generate and metadata is omitted, with security regression coverage.

- [x] Remove copy inputs/template summary. Generate one print set: Multi-Up fills every cell with a full book; Sequential/Saddle generate one book; Repeat generates one duplex sheet. Ignore legacy copy values on regeneration and instruct collated printer-controlled quantities.
