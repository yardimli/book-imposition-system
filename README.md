# Folio — book interior imposition

A working local application for single-page, reading-order book PDFs. React + TypeScript + Tailwind, FastAPI, a separate SQLite-backed worker, and pikepdf. The initial finishing mode is duplex cut-and-stack. Covers are out of scope.

## Current capability

- Upload a real PDF, inspect trim and bleed, and retain it as a project.
- Five size presets, custom dimensions, original-size placement, cream/white stock selection.
- Automatic grid fit in both page orientations; manual choice among valid candidates.
- Detected/manual uniform bleed, sheet margin, gutters, crop marks, registration crosses.
- Duplex position AND head-direction transforms, back-side calibration offsets, copies and cutting batches.
- Generate real vector-preserving PDFs in a separate worker; inspect final output dimensions to 0.001 mm.
- Preview the generated PDF in the browser, including front/back and mirrored through-sheet overlay.
- Download original completed files and immutable JSON manifests with hashes, settings, layout and engine version.
- Projects do not expire. Only explicit deletion removes retained source and output files.

**This release exports ordinary PDFs, not certified PDF/X.** PDF/X-1a and PDF/X-3 are intentionally disabled until a suitable conversion and independent validation engine are integrated. It has not been physically approved on your Xerox/Fiery machine. Original-color preservation cannot also promise unchanged RGB when a future PDF/X-1a conversion requires CMYK. See `todo.md` for remaining work.

## Local Windows / Apache

Requirements: Node.js 22+, Python 3.12+, Apache with PHP cURL and mod_rewrite. Keep `.htaccess` enabled. The root `index.html` and `assets/` are generated output; edit `frontend/` instead.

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
3. Match this project's long-edge/short-edge duplex choice. Confirm the controller's feed/flip interpretation with a proof.
4. Set Fiery quantity to **1**. The exported PDF already includes the requested book copies.
5. Keep physical sheets in ascending PDF sheet order with fronts up. For each copy/batch, cut cells and stack piles left-to-right, top-to-bottom as viewed on the front.
6. Blank padding belongs at the end of each copy. Retain the blank back of an odd final page.
7. Confirm the actual Xerox model, Fiery version, printable area and output-stack behavior before production.

The source color is preserved by native PDF composition. The display preview is not a color proof. The sample uses standard PDF fonts and is for geometry/order checks, not PDF/X certification.

## Geometry decisions

- Input trim comes from TrimBox, falling back to CropBox when absent. This version rejects a user trim that disagrees with source geometry; it does not crop or scale by guesswork.
- Automatic bleed uses the minimum explicitly declared bleed available on every page. Manual bleed cannot exceed the source MediaBox beyond trim. Page boxes describe space, not proof that artwork fills it.
- Uniform bleed and margins are supported initially. Independent edges are pending.
- Enabling marks reserves an additional 6 mm outside the artwork grid. Calibration offsets reserve additional clearance. Consequently, theoretical no-margin capacities may be reduced.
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
