# Book Imposition System — implementation tracker

Updated: 2026-09-27. `[x]` implemented and checked; `[ ]` pending. This is a working application roadmap, not a claim of production certification.

## Confirmed requirements
- [x] Interior-only scope; source is single pages in reading order.
- [x] React/TypeScript/Tailwind frontend; Python/FastAPI/pikepdf backend selected.
- [x] Output folder F:\GitHub\book-imposition-system; Apache preview at /book-imposition-system/.
- [x] Original color preservation, cream/white stock, original-size placement.
- [x] Keep projects until explicitly deleted; immutable job snapshots and exact repeat downloads.
- [x] Legacy PDF/X export must be validated, never merely relabelled.

## Foundation and deployment
- [x] Install isolated dependencies; build static frontend for Apache.
- [x] Private data directory, SQLite database, API and separate durable worker.
- [x] Apache gateway and local launch script; Ubuntu deployment instructions.
- [x] Input limits, safe filenames, API error handling, interrupted-job recovery.
- [x] Shared-password authentication from private .env, sessions, CSRF and login limits.
- [ ] Verify live HTTPS deployment; separate multi-user project ownership remains out of scope.
- [ ] Automated backups/restoration, migrations, monitoring and upgrade process.

## Responsive frontend
- [x] Project dashboard: create, open, rename, delete and source upload.
- [x] Desktop settings/preview split; mobile tabs and accessible controls.
- [x] Source inspection: page count, trim, bleed, warnings.
- [x] Five size presets and custom trim/sheet settings in mm.
- [x] Cream/white stock; copies, cutting batch size, margin and gutter.
- [x] Auto/manual bleed; crop marks and registration crosses.
- [x] Duplex flip and horizontal/vertical back offsets.
- [x] Auto layout with page count, sheets, blanks and alternatives.
- [x] Render actual generated PDF with PDF.js, front/back and through-sheet view.
- [x] Job progress, history, output download and manifest download.
- [x] Clear output status: dimension checked, ordinary PDF; PDF/X unavailable until validated.
- [ ] Source replacement/version UI, project duplication, advanced independent edge controls.
- [ ] Reusable named stock/printer presets and guided calibration UI.

## PDF engine
- [x] Inspect PDF boxes, inherited rotation, UserUnit, explicit versus fallback bleed.
- [x] Reject damaged/encrypted PDFs, mixed trim dimensions, printable annotations/forms when unsupported.
- [x] Fit grid candidates in both page rotations including bleed, margin, gutters and mark clearance.
- [x] Deterministic cut-and-stack sequence, copies and partial batches; correct blank backs.
- [x] Long/short-edge duplex mapping; no mirrored text; back offset clearance checks.
- [x] Native PDF object composition; preserve source resources and output intent.
- [x] Vector crop/registration marks and original-size placement.
- [x] Reopen and verify final page dimensions/page count; output hash and validation report.
- [x] Separate two-sided calibration target PDF with ruler; settings snapshot saved alongside it.
- [ ] Optional manual-duplex exports, right binding, page ranges and intentional blank insertion.
- [ ] Folded signatures/saddle stitch/creep only if actual machine workflow needs them.

## Storage and reproducibility
- [x] Source hashes, immutable job settings, layout/calibration snapshots and engine/dependency versions.
- [x] Retain original input and completed files; no automatic project expiry.
- [x] Job cancellation/retry, atomic publication, safe project deletion.
- [x] Separate instructions from production pages.
- [x] Regenerate from old settings; label engine changes versus exact-file redownload.
- [ ] Disk-space enforcement and orphan-file reconciliation.

## PDF/X and Xerox production gate
- [x] Fiery controller confirmed by user and incorporated in instructions.
- [ ] Confirm Xerox model, Fiery version, sheet limits and output-stack order.
- [ ] Select and integrate licensed or otherwise suitable PDF/X conversion/preflight engine.
- [ ] Exact PDF/X edition selection, output ICC profile and black-preservation policy.
- [ ] High-quality transparency flattening; controlled RGB conversion where required.
- [ ] Independently validate final PDF/X compliance; recheck geometry after conversion.
- [ ] Store validation report, conversion engine/profile versions and final hashes.
- [ ] Spot-color/overprint/transparency print verification.
- [ ] Physical duplex calibration and numbered print/cut/assemble/bind acceptance on cream and white stock.

## Tests
- [x] Grid fit and all five presets, tight bleed limits and no-fit errors.
- [x] Sequence: every source page once per copy; odd books, full/partial batches.
- [x] Physical front/back cell mapping for both flip modes and rotated placement.
- [x] PDF dimensions, page origins, rotations, bleed clipping, source text/color resources.
- [x] API upload/generation/download/delete and durable worker workflow.
- [x] Browser verification through Apache; mobile layout and stale-preview handling.
- [x] Render final generated PDF and visually inspect marks, content and alignment.
- [ ] Large-file/performance/security/backup-restore test suite.

## Assumption requiring machine confirmation
Initial mode is duplex cut-and-stack: keep sheets in ascending order with fronts up; cut cells; stack front-view cells left-to-right, top-to-bottom within each batch. The machine/RIP must deliver or be restacked into that order. Copies are expanded in the PDF: print quantity must be 1.

## Verification log
- 2026-09-27: 38 Python tests passed (37-suite run plus inherited-rotation edge case); TypeScript check and production build passed.
- npm audit: 0 known vulnerabilities after updating PDF.js to 6.3.289.
- Apache upload/generation/preview verified using a real numbered sample PDF.
- Private backend source and local service configuration return HTTP 403 through Apache.
- Ordinary PDF geometry is verified in software; PDF/X certification and physical Fiery approval remain open.


- Desktop and 390 px mobile browser checks passed; settings/preview tabs, real PDF rendering and through-sheet overlay verified.
- Four-up short-edge export and two-sided calibration PDF rendered and visually inspected.

## Remaining interface details from the full specification
- [ ] Upload cancellation and source thumbnails; richer inspection of fonts/color resources.
- [ ] Independent page-edge bleed and outer margins; manual trim-region selection.
- [ ] Preview zoom, side-by-side views and trim/bleed overlays; rejected-candidate explanations.
- [ ] Complete project duplication and in-project source-version replacement.
- [ ] Named printer/stock/job preset management; guided calibration measurements.
- [ ] Job instruction-sheet download; PDF instructions currently shown in the app and saved in manifest.
- [ ] Exact Fiery version/model validation and operator-approved print presets.


## Ubuntu source builds
- [x] Add scripts/build-server.sh for building private source and publishing to /var/www/thelastparagraph/book-imposition-system.
- [x] Add DEPLOY-UBUNTU.md with exact upload paths, requirements and update workflow.
- [x] Check Bash script syntax.
- [ ] Run the build and authenticated API smoke test on the actual Ubuntu server.


## Password protection and security review
- [x] Responsive password screen and logout; protect every project/file API route.
- [x] Private dotenv setup, expiring/revocable sessions, CSRF and login throttling.
- [x] Harden PHP gateway, paths, errors, request limits and Apache headers.
- [x] Bounded PDF subprocesses, Linux resource limits and active-content rejection.
- [x] Restricted Ubuntu service templates and private deployment instructions.
- [x] Security regression tests; 44 Python tests passed locally.
- [ ] Validate Linux resource limits and systemd restrictions on the actual server.
- [ ] Optional dedicated isolated PDF-processing container/VM for hostile uploads.
- [ ] Full live-host security assessment and backup/restore tests.

- 2026-09-27 security verification: 44 Python tests passed; TypeScript/build and PHP syntax passed. Apache login, protected source download, logout, cross-origin rejection and private-file denial passed. Desktop and 390 px login layout checked, with no horizontal overflow. npm and installed Python dependency audits report zero known advisories after upgrading pip to 26.2.1.

## Username login
- [x] Add username field prefilled with admin, configurable through FOLIO_USERNAME in .env.
- [x] Require matching username and password; invalidate sessions when username changes.
- [x] Nine authentication/API tests passed; production build and Apache username login/logout checks passed; published login form verified.



## v0.2 planning — BookCoverZone Imposition Service

Prepared 2026-09-28. See [todo-v0.2.md](todo-v0.2.md) for the complete planning checklist. Application code has not been changed for v0.2.

- [ ] Confirm the four workflow page-order definitions, padding behavior and duplex convention.
- [ ] Manual Rows × Columns, workflow-specific controls and explicit fit explanations.
- [ ] Top/bottom/inside/outside bleed detection and selection from existing PDF artwork.
- [ ] Independent fixed centre-cross toggle on both duplex sides.
- [ ] Help for every option and complete English/Turkish interface.
- [ ] BookCoverZone Imposition Service branding and <BookName>_BookCoverZone_IMPOSITION.pdf downloads.
- [ ] Versioned settings, migration, workflow tests and physical Fiery acceptance.

Existing unimplemented features remain pending; this plan does not claim PDF/X certification.

## v0.2 implementation — 2026-09-28

- [x] Implement the approved four-workflow release, explicit grid, per-edge bleed, centre cross, English/Turkish help/UI and BookCoverZone naming.
- [x] Preserve historical projects/exports; complete 72 automated tests and local Apache/PHP end-to-end verification.
- [x] Provide existing-server upgrade steps in UPGRADE-v0.2.md.
- [ ] Deploy/verify on Ubuntu and physically approve numbered Fiery proofs.

See todo-v0.2.md for the current detailed completion checklist and retained production limitations.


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
- [x] 37 regression tests and production build passed; supplied 65-page PDF inspected successfully and generated 18 imposed sides with mixed-trim warnings and verified sheet geometry.
- [x] Accept catalog C2PA provenance attachments and passive opening-view destinations with EN/TR warnings; remove them from imposed output while preserving source. Executable actions and other attachments remain blocked. Upload failures now open a dismissible HTML dialog showing the filename and server error; hints retain the error. Both supplied PDFs passed inspection/export; metadata absence verified; frontend build and targeted tests passed.

- [x] Remove copy inputs/template summary. Generate one print set: Multi-Up fills every cell with a full book; Sequential/Saddle generate one book; Repeat generates one duplex sheet. Ignore legacy copy values on regeneration and instruct collated printer-controlled quantities.
- [x] Frontend build passed; regression checks cover full 2/3/4-position grids, ignored old copy counts, odd-page padding and duplex ordering.

- [x] Accept application/c2pa provenance attachments with the existing warning and output removal; retain active-content and unrelated attachment checks. Add upload-to-export regression coverage.

- [x] Add Two-booklet Saddle Stitch workflow (EN/TR): fixed 2 x 2, upright/rotated spreads, paired duplex backs, signature padding, two-book output count and cutting instructions.
- [x] Two-booklet validation: 70 targeted tests passed, including duplex reflection, both binding directions, rotation, signature padding, bleed clipping and exported PDF structure; production frontend build passed.

- [x] Add bilingual OpenRouter setup chat, four exchanges per project, validated settings edits, immediate drawing updates and a blocking spinner. Test with simulated provider responses.

- [x] Sample and cache body-text bounds, calculate duplex back offsets, flag inconsistent layouts, offer OpenRouter image analysis (checked by default, respecting changes within the open chat) and a local proof overlay.
