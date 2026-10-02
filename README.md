# PrintReady Imposition Service — v0.2

A working local application for single-page, reading-order book PDFs. React + TypeScript + Tailwind, FastAPI, a separate SQLite-backed worker, and pikepdf. Four workflows are available: Sequential Cut & Stack, Multi-Up Cut & Stack, Saddle Stitch, and Duplex Step & Repeat. Covers are out of scope.

## Current capability

- Upload a real PDF, inspect trim and bleed, and retain it as a project.
- Five size presets, custom dimensions, original-size placement, cream/white stock selection.
- Automatic fit or an exact manual Rows × Columns grid, with upright/rotated placement.
- Per-page detection of existing top/bottom/inside/outside bleed, manual overrides and independent edge toggles.
- English/Turkish interface, contextual question-mark help, fixed sheet-centre cross, and PrintReady filenames.
- Duplex position AND head-direction transforms, back-side calibration offsets, copies and cutting batches.
- Generate real vector-preserving PDFs in a separate worker; inspect final output dimensions to 0.001 mm.
- Preview the generated PDF in the browser, including front/back and mirrored through-sheet overlay.
- Download original completed files and immutable JSON manifests with hashes, settings, layout and engine version.
- Projects do not expire. Only explicit deletion removes retained source and output files.

**This release exports ordinary PDFs, not certified PDF/X.** PDF/X-1a and PDF/X-3 are intentionally disabled until a suitable conversion and independent validation engine are integrated. It has not been physically approved on your Xerox/Fiery machine. Original-color preservation cannot also promise unchanged RGB when a future PDF/X-1a conversion requires CMYK. See `todo.md` for remaining work.

## Local Windows / Apache

Requirements: Node.js >=22.13, Python 3.12+, Apache with PHP cURL and mod_rewrite. Keep `.htaccess` enabled. The root `index.html` and `assets/` are generated output; edit `frontend/` instead.

```powershell
cd F:\GitHub\book-imposition-system
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
npm.cmd ci
.\.venv\Scripts\python.exe scripts\make_sample.py
.\scripts\publish-local.ps1
.\.venv\Scripts\python.exe scripts\configure-auth.py --origin http://localhost
.\scripts\start-local.ps1
```

Open http://localhost/book-imposition-system/ . Start-local remembers an explicitly supplied `-DataDirectory` in `.local/runtime.json`; otherwise it defaults to `%LOCALAPPDATA%\FolioImposition`. The directory must remain outside the web root. The API binds to 127.0.0.1:8765. Start-local starts one API and one worker with hidden windows. Stop with `scripts/stop-local.ps1`.

`api.php` forwards to the private Python API. All projects and downloads require a password session. Open the generated local `.env` to retrieve or change `FOLIO_PASSWORD`; restart the API after edits. Keep this file private and out of Git. Use a different password and secret on Ubuntu. Missing credentials keep access locked. The workspace is shared by everyone who knows the password.

## Development and checks

```powershell
npm.cmd run check
npm.cmd run build
New-Item -ItemType Directory .local -Force
.\.venv\Scripts\python.exe -m pytest -q --basetemp=.local/test-run
```

Use a fresh `--basetemp` directory if previous test files are in use. Tests cover layout capacity, sequence reconstruction by physical front/back coordinates, head orientation, source rotation and UserUnit, output geometry, cancellation, immutable job snapshots, and project API lifecycle.

`npm run dev` serves the frontend through Vite and forwards its API requests to Apache. Run `scripts/publish-local.ps1` to refresh the Apache version. Committed dependency locks record the installed versions; `requirements-lock.txt` captures the current tested Python installation.

## Fiery operator instructions

1. Match the selected sheet size and stock in Fiery and the tray.
2. Use 100% / Actual Size; disable Scale to Fit and additional booklet/N-up imposition.
3. Use the derived **Fiery duplex setting** shown beside the preview and saved in the job instructions. It accounts for page rotation and sheet orientation; it can differ from the binding-oriented artwork toggle. Confirm it with a physical proof.
4. Set Fiery quantity to **1**. The exported PDF already includes the requested book copies.
5. Follow the saved workflow-specific finishing instructions. Sequential combines cut piles; Multi-Up keeps each cell as a separate complete book; Saddle Stitch nests and folds each signature; Duplex Step & Repeat repeats selected front and back pages on matching grids.
6. In cut-and-stack modes remove trailing whole blank leaves, retaining the blank reverse of an odd final page. In saddle stitch retain signature padding; do not remove leaves required by the fold.
7. Confirm the actual Xerox model, Fiery version, printable area and output-stack behavior before production.

The source color is preserved by native PDF composition. The display preview is not a color proof. The sample uses standard PDF fonts and is for geometry/order checks, not PDF/X certification.

## Geometry decisions

- Input trim comes from TrimBox, falling back to CropBox when absent. This version rejects a user trim that disagrees with source geometry; it does not crop or scale by guesswork.
- v0.2 reads declared and available bleed separately for every edge of every page, including rotation and UserUnit. Missing explicit box pairs produce zero detected bleed for that page. Manual values cannot exceed available source bounds. PDF boxes do not prove artwork fills the space.
- Inside/outside follows source-page parity, binding side and first-page-side selection. Step & Repeat uses physical Left/Right labels. No bleed artwork is invented.
- Fit uses a conservative symmetric envelope from the largest selected bleed on each axis. Disabling an inside edge changes clipping but may not reduce grid spacing if the opposite edge is larger. Saddle sheets meet at the trim fold, where inside bleed is clipped.
- v0.2 reserves the actual mark reach: 4 mm for crops, 4.5 mm for corner crosses, plus 0.05 mm stroke allowance. Margins, bleed, gutter and back offsets require additional space. v0.1 jobs retain their original 6 mm reserve.
- The optional centre cross uses 6 mm horizontal and vertical spans, 0.25-point black grayscale strokes, fixed at the exact sheet centre on both sides. It does not follow back offsets and can mark finished artwork.
- Saddle stitch has no creep compensation. 0 pages/signature makes one booklet; positive values must be multiples of four. Multi-Up Copies is the total number of books, not books per cell; unoccupied cells in the last group remain blank.
- Crop marks are drawn around the grid perimeter at each cut coordinate, rather than across adjacent artwork.
- Back placement reflects the relevant physical sheet axis, while artwork is rotated (not mirrored) so leaf heads align after duplexing.

## Ubuntu deployment

Follow DEPLOY-UBUNTU.md for the exact server paths, private `.env`, build commands, Apache configuration and restricted systemd services. See SECURITY.md for the security review and remaining limitations. MariaDB is not used by this release.

## Safety of stored outputs

The source PDF, original completed output, settings and hashes are retained. Changing settings does not mutate existing exports. A new engine version may generate different bytes: download the original saved file when exact byte reproduction is required. Deleting a project permanently removes its live data; backup retention is a separate policy.

## Server-side frontend builds
See DEPLOY-UBUNTU.md. Upload source to /opt/folio and run: bash scripts/build-server.sh. The default public destination is /var/www/thelastparagraph/book-imposition-system. The build preserves the configured PHP gateway and private project data.


## Login username

Set `FOLIO_USERNAME=admin` in the private `.env` file. If omitted, the server defaults to `admin`. The login form starts with `admin`; enter your configured username if changed. Usernames are case-sensitive and limited to 64 characters. Restart the API after editing credentials. Changing the username also invalidates existing sessions. This remains a single shared account.

## v0.2 upgrade and verification

Follow [UPGRADE-v0.2.md](UPGRADE-v0.2.md) for an existing Ubuntu installation. Existing projects keep v0.1 geometry until you select **Enable v0.2**. The latest completed PDF is downloadable from the editor footer; a successful rebuild replaces the previous output. New PDFs use `<BookName>_PrintReady_IMPOSITION.pdf`; the title is captured when the job is created.

The current automated suite passes 76 tests. Local Apache/PHP upload, all four worker paths, Unicode downloads, Turkish calibration and logout protection were checked. Ubuntu deployment and physical Fiery proofs remain operator acceptance tasks. See [todo-v0.2.md](todo-v0.2.md).

## Duplex Step & Repeat (engine 0.2.1)

Select a **Front source page** and **Back source page**. Every front grid cell repeats the front page; every matching back cell repeats the back page with the configured physical duplex mapping, rotation and alignment offsets. Copies means physical sheets, so 3 copies produce 6 PDF pages. Only the selected pair is repeated; this mode does not impose the entire book. Use Sequential Cut & Stack for a complete book.

New projects default to source pages 1 and 2 (1 and 1 for a one-page source). Previously downloaded single-sided exports are retained unchanged and identified as outdated when preparing a new duplex job. Upload both backend and frontend when upgrading, rebuild the frontend and restart both Python services.



### Reusable settings templates

Use **Save as template** in the book heading to save current settings under a unique name. **New project** in the top bar opens the template selector and settings summary before choosing a PDF. Templates are stored in the private SQLite database and remain independent of the source book. Default settings detect book trim; named templates retain their dimensions and page selections, with mismatches shown after PDF inspection. Validation overrides are not reused. See UPGRADE-v0.2.md for server update instructions.

