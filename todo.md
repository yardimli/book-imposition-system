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
