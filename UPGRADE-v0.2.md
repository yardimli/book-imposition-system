# Upgrade the existing Ubuntu server to v0.2

BookCoverZone Imposition Service. Public URL: https://thelastparagraph.com/book-imposition-system/

Use this guide for your existing installation. Keep `/opt/folio/.env`, `/opt/folio/.python`, `/opt/folio/.venv` and all of `/var/lib/folio`. Do not repeat the first-install Python setup. MariaDB is not used.

## 1. Back up before uploading

Wait for running exports to finish, then run as `ubuntu`:

```bash
sudo systemctl stop folio-api folio-worker
sudo install -d -m 0700 /var/backups/bookcoverzone
stamp=$(date +%Y%m%d-%H%M%S)
sudo tar --exclude='opt/folio/node_modules' --exclude='opt/folio/.venv' --exclude='opt/folio/.python' --exclude='opt/folio/.tools' --exclude='opt/folio/.local' \
  -czf "/var/backups/bookcoverzone/before-v02-$stamp.tar.gz" -C / \
  opt/folio var/lib/folio var/www/thelastparagraph/book-imposition-system
sudo chmod 0600 "/var/backups/bookcoverzone/before-v02-$stamp.tar.gz"
```

Stopping both processes makes the SQLite/PDF backup consistent. This backup contains private books and `.env`; keep it outside Apache's public directories. Save the displayed timestamp for rollback.

## 2. Upload source to `/opt/folio`

Upload/replace these items from `F:\GitHub\book-imposition-system`:

- `backend/`, `frontend/`, `scripts/`, `tests/`
- `package.json`, `package-lock.json`, `tsconfig.json`, `vite.config.js`
- `requirements.txt`, `requirements-lock.txt`, `requirements-dev.txt`
- `api.php`, `sample-interior.pdf`
- `README.md`, `DEPLOY-UBUNTU.md`, `UPGRADE-v0.2.md`, `todo.md`, `todo-v0.2.md`, `SECURITY.md`

Include the new backend files `legacy_engine.py`, `workflows.py`, `instructions.py`, `filenames.py` and `calibration.py`, and frontend `i18n.tsx` / `tr.json`.

Exclude `.env`, `.venv`, `.python`, `.tools`, `.local`, `node_modules`, caches, private data, ZIP archives, root `index.html`, root `assets/`, and `dist/`. Do not upload source into `/var/www/thelastparagraph/book-imposition-system`.

If root ownership prevents uploading/building, fix ownership of this **private application directory only**:

```bash
sudo chown -R ubuntu:folio /opt/folio
sudo chmod 0640 /opt/folio/.env
```

The `folio` service account must already exist from the working installation. Leave `/var/lib/folio` owned by `folio`; do not make the runtime service the owner of source code.

## 3. Install the new dependency and build on the server

Run as `ubuntu`; do not prefix pip or npm with sudo:

```bash
cd /opt/folio
umask 022
sudo apt install fonts-dejavu-core
.venv/bin/python -m pip install -r requirements-lock.txt
sudo -u folio /opt/folio/.venv/bin/python -c "import fastapi, uvicorn, pikepdf, dotenv, reportlab; print('Service access OK')"
bash scripts/build-server.sh
install -m 0644 api.php /var/www/thelastparagraph/book-imposition-system/api.php
```

`reportlab` and the DejaVu font provide Turkish calibration labels. The build runs `npm ci`, TypeScript checking and Vite, and publishes generated assets to the correct subdirectory. It does not overwrite your private `.env` or project data. If the build fails, fix the reported error before continuing; use rollback below if needed.

## 4. Restart both services together

The display descriptions have changed, but the unit IDs remain `folio-api` and `folio-worker`:

```bash
sudo install -m 0644 scripts/folio-api.service /etc/systemd/system/folio-api.service
sudo install -m 0644 scripts/folio-worker.service /etc/systemd/system/folio-worker.service
sudo systemctl daemon-reload
sudo systemctl restart folio-api folio-worker
sudo systemctl --no-pager --full status folio-api folio-worker
curl -sS http://127.0.0.1:8765/api/auth/session
```

The last response should contain `"configured":true`. An unauthenticated terminal check normally reports `"authenticated":false`. Your existing username/password still apply; no credential reset is required.

## 5. Verify the upgrade

1. Reload https://thelastparagraph.com/book-imposition-system/ and log in. The footer should show v0.2.
2. Old projects remain on the original geometry until you click **Enable v0.2**. Historical PDFs remain unchanged and downloadable under **Exports**.
3. Upload a numbered test PDF. Try manual 2 × 2, inspect front/back overlay and generate a new PDF. Its filename should end `_BookCoverZone_IMPOSITION.pdf`.
4. Test Multi-Up with 4 copies on a 2 × 2 grid: cutting produces four independent books. Saddle stitch forces 1 × 2; 0 pages/signature means one booklet. Duplex Step & Repeat repeats your selected front/back source pages on matching grids.
5. Switch to Türkçe, download a calibration file, and confirm readable Turkish characters. Check top/bottom/inside/outside bleed against the source page boxes.
6. Log out and verify private project/download URLs return 401. Check that `/.env` under the application URL is 403 or 404.
7. Print a numbered proof at 100% with **the derived Fiery duplex setting shown for that export**, Fiery copies = 1, and no additional Fiery booklet/N-up imposition. Cut/fold and inspect page order and registration before production.

No physical printer test or live Ubuntu upgrade has been performed by the local development session. The source retains colors/vectors, but exports are still ordinary PDFs, **not certified PDF/X-1a or PDF/X-3**. Saddle stitch has no creep compensation.

## Rollback

No database schema migration is introduced by v0.2. To return to the previous application, stop both services and restore **source and public files only** from the selected backup. Keep current private data unless you intentionally want a full data restore (which would discard projects created after the backup):

```bash
sudo systemctl stop folio-api folio-worker
# Replace TIMESTAMP with the actual backup suffix from step 1.
sudo tar -xzf /var/backups/bookcoverzone/before-v02-TIMESTAMP.tar.gz -C / \
  opt/folio var/www/thelastparagraph/book-imposition-system
cd /opt/folio
.venv/bin/python -m pip install -r requirements-lock.txt
sudo systemctl restart folio-api folio-worker
```

v0.2 settings are not understood by the older engine. Use retained PDFs when rolling back; do not regenerate v0.2 projects using v0.1. For a complete rollback including database/settings, arrange a maintenance window and restore the matching `/var/lib/folio` snapshot only after preserving any newer projects. Review private logs with `sudo journalctl -u folio-api -u folio-worker -n 100 --no-pager`.


## Marks / validation override patch (engine 0.2.2)

Upload these changed source files into `/opt/folio`, preserving relative paths:

- `backend/engine.py`, `backend/workflows.py`, `backend/instructions.py`
- `frontend/main.tsx`, `frontend/style.css`, `frontend/tr.json`
- Optional development records: `tests/test_overrides.py`, `todo.md`, `todo-v0.2.md`, this guide.

Then run:

```bash
cd /opt/folio
bash scripts/build-server.sh
sudo systemctl restart folio-api folio-worker
```

No dependencies or database migrations change. Preserve the server's `.env`, Python environment and private project data. Hard-refresh the browser after deployment. This patch assumes the preceding duplex-repeat v0.2 update is installed; otherwise upload the complete current source using the main upgrade steps above.

The fourth mark toggle reserves no space and clips marks at sheet edges. “Export anyway” bypasses geometric checks for that export only; it does not bypass security, malformed PDFs, invalid page selections, job limits or unavailable PDF/X conversion. Forced exports carry persistent warnings. Use a physical proof before production.


## Preview zoom patch (frontend only)

Upload `frontend/main.tsx`, `frontend/style.css`, and `frontend/tr.json` into the matching directories under `/opt/folio`, then run `cd /opt/folio && bash scripts/build-server.sh`. No backend restart is needed for this patch. Alternatively upload the newly built `dist/index.html` and complete `dist/assets/` into `/var/www/thelastparagraph/book-imposition-system/`. Hard-refresh the browser.

Normal keeps the existing preview size; Fit width fills the available stage width. Open full resolution opens the exported PDF at the selected front/back page; Overlay mode opens its front page. The browser's PDF viewer supports further zoom without reducing the PDF's original quality.


## Separate X/Y gutters and position editing (engine 0.2.3)

Upload `backend/engine.py`, `backend/workflows.py`, `frontend/main.tsx`, `frontend/i18n.tsx`, and `frontend/tr.json` into their matching paths under `/opt/folio`. Optionally upload `tests/test_xy.py` and the updated TODO files. Then run:

```bash
cd /opt/folio
bash scripts/build-server.sh
sudo systemctl restart folio-api folio-worker
```

Hard-refresh the browser. No dependencies or database migration changed. Preserve `.env`, `.venv` and project data. Separate gutters add space beyond the bleed envelopes; custom column/row positions are absolute trim origins from the front sheet's bottom-left. Editing positions locks the grid/orientation; reset returns to calculated centring. Old settings keep their previous common gutter until edited.


## Numbered settings tabs patch (frontend only)

Upload `frontend/main.tsx`, `frontend/style.css`, and `frontend/tr.json` to matching paths in `/opt/folio`. Run `cd /opt/folio && bash scripts/build-server.sh` and hard-refresh. No backend restart is needed if the preceding engine 0.2.3 coordinate update is already installed. Otherwise apply that update first. Tab 04 shows all column-X and row-Y fields directly; a 2x2 grid has two per axis.


## Import normalization patch (engine 0.2.4)

Upload `backend/engine.py`, `frontend/main.tsx`, and `frontend/i18n.tsx` into the matching paths under `/opt/folio`. Optionally upload `tests/test_import_warnings.py` and the TODO files. Then run:

```bash
cd /opt/folio
bash scripts/build-server.sh
sudo systemctl restart folio-api folio-worker
```

Hard-refresh and upload previously rejected PDFs again. No dependency or database migration is needed. Preserve `.env`, `.venv`, and private project data. Reversed rectangle coordinates are normalized in memory; originals stay unchanged. Annotations are accepted with detailed warnings but omitted from imposed PDFs, not flattened. Active-content/attachment checks remain enforced.


## Step 01 original download (frontend only)

Upload `frontend/main.tsx` and `frontend/tr.json` into matching paths under `/opt/folio`, then run `cd /opt/folio && bash scripts/build-server.sh`. Hard-refresh the browser. No backend restart is needed; the existing authenticated source endpoint downloads the unchanged uploaded PDF.


## New-project mark defaults

Upload `backend/app.py` and `frontend/main.tsx` to their matching paths under `/opt/folio`. Run `bash scripts/build-server.sh` there, then `sudo systemctl restart folio-api`. Hard-refresh. Applies to new projects only; saved projects retain their mark settings.

## Standard saddle stitch and generation UI (engine 0.2.5)

Upload `backend/engine.py`, `backend/workflows.py`, `backend/app.py`, `frontend/main.tsx`, `frontend/style.css`, `frontend/i18n.tsx`, and `frontend/tr.json` into their matching paths under `/opt/folio`. Also upload `tests/test_saddle_layout.py` and the updated TODO files if keeping server source/tests current.

```bash
cd /opt/folio
bash scripts/build-server.sh
sudo systemctl restart folio-api folio-worker
```

Hard-refresh the browser. No dependency or database migration is needed. Preserve `.env`, virtual environments and private data. The editor uses manual Rows/Columns. Saddle Stitch supports 1x2 upright or 2x1 rotated with standard booklet ordering and zero fold gutter. Regenerate existing exports to use changed settings; saved PDFs remain unchanged. Generation now displays a full-page progress overlay. A warning label identifies supported geometric overrides, invoked through the normal Generate imposition button.

## Compact header and upload spinner (frontend only)

Upload `frontend/main.tsx`, `frontend/style.css` and `frontend/tr.json` to matching paths under `/opt/folio`. Run `cd /opt/folio && bash scripts/build-server.sh`, then hard-refresh. No backend restart or dependency change is needed for this patch. New project is now in the top bar; a full-page spinner remains visible throughout upload, inspection and opening the new project.


## PDF preview loading spinner (frontend only)

Upload frontend/main.tsx, frontend/style.css and frontend/tr.json to their matching paths under /opt/folio, run bash scripts/build-server.sh from /opt/folio, then hard-refresh. No backend restart required.


## Named settings templates and compact sidebar

Upload these files into matching paths under `/opt/folio`:

- `backend/app.py`, `backend/store.py`
- `frontend/main.tsx`, `frontend/Templates.tsx` (new), `frontend/style.css`, `frontend/tr.json`
- `api.php` (required: forwards the selected template ID during upload)
- `tests/test_templates.py` and updated documentation if keeping server source/tests current

Then run:

```bash
cd /opt/folio
bash scripts/build-server.sh
sudo systemctl restart folio-api
```

Hard-refresh the browser. The API automatically creates an additional `templates` table in the existing private SQLite database; existing projects and exports are preserved. No dependency changes are required. Back up `/var/lib/folio`, including `folio.sqlite3`, to preserve templates. Do not replace `.env` or private data.

Use Save as template in a book's heading to name its settings snapshot. New project in the top bar opens a template selector with an overview, then Choose PDF. Default settings detect the new PDF's trim; saved templates retain their stored trim/settings. Automatic bleed is re-read from the new file and mismatches remain visible. The per-export validation override is never inherited. Template names must be unique; saving with another name creates another independent snapshot.

## Live distance diagram

Upload `backend/app.py`, `frontend/main.tsx`, `frontend/Distances.tsx` (new), `frontend/style.css` and `frontend/tr.json` to their matching paths under `/opt/folio`. Optionally include `tests/test_distances.py` and the updated TODO files. Run:

```bash
cd /opt/folio
bash scripts/build-server.sh
sudo systemctl restart folio-api
```

Hard-refresh. No dependencies or database changes. The Distances button switches the preview to current-settings geometry; select a numbered measurement to highlight its arrow. Diagnostic warnings never enable an export override or alter a saved PDF.


## Distance measurements beside the drawing (frontend only)

Upload frontend/Distances.tsx and frontend/style.css to /opt/folio/frontend, run bash scripts/build-server.sh from /opt/folio, then hard-refresh. No service restart needed for this layout-only change.


## Unified Setup sidebar (frontend only)

Pull the latest committed source in `/opt/folio`, then run `bash scripts/build-server.sh` and hard-refresh. No Python service restart or database migration is needed if the previous distance endpoint is already deployed.

For manual upload, changed files are `frontend/main.tsx`, `frontend/Distances.tsx`, `frontend/EditorDialog.tsx` (new), `frontend/i18n.tsx`, `frontend/style.css` and `frontend/tr.json`.

Setup contains the technical diagram and editable right sidebar. Interior, Output and Exports are header dialogs. Preview requires a generated PDF; warnings and the footer remain present in both views. The size-preset dropdown is removed; enter trim and sheet dimensions manually or use a named template when creating a project.


## Missing logo after Git clone

The assets/ ignore rule previously excluded frontend/assets too. Commit the corrected .gitignore and frontend/assets/bookcoverzone-icon-128.png from the development machine, then push. On Ubuntu run git pull --ff-only followed by bash scripts/build-server.sh. No service restart required. The npm install-scripts warning is separate from the missing image error.


## Compact Setup controls (frontend only)

Changed source: frontend/main.tsx, frontend/Distances.tsx and frontend/style.css. After committing and pushing, run git pull --ff-only and bash scripts/build-server.sh in /opt/folio, then hard-refresh. No service restart or database migration required.


## Load template into an existing book (frontend only)

Changed source: frontend/main.tsx, frontend/Templates.tsx, frontend/tr.json. Commit and push these changes, then in /opt/folio run git pull --ff-only and bash scripts/build-server.sh. Hard-refresh the browser. No backend restart or migration needed. Load template replaces settings; generate a new PDF to create an export with them.


## Windowed workspace (frontend only)

Changed source: frontend/main.tsx, frontend/Distances.tsx and frontend/style.css. After committing and pushing, run git pull --ff-only and bash scripts/build-server.sh in /opt/folio, then hard-refresh. No backend restart or migration required.


## Compact preview information (frontend only)

Changed source: frontend/main.tsx, frontend/Distances.tsx, frontend/style.css and frontend/tr.json. Commit and push, then git pull --ff-only and bash scripts/build-server.sh in /opt/folio. Hard-refresh. No service restart required.


## Inspection dialog (frontend only)

Changed source: frontend/main.tsx, frontend/style.css and frontend/tr.json. After commit/push, pull and rebuild with bash scripts/build-server.sh, then hard-refresh. No service restart required.


## Project sidebar polish (frontend only)

Changed source: frontend/main.tsx, frontend/style.css and frontend/tr.json. Commit/push, then pull and run bash scripts/build-server.sh on the server; hard-refresh. No service restart required.


## Template rename and delete (frontend + API)

Changed source: backend/app.py, frontend/Templates.tsx, frontend/main.tsx, frontend/tr.json; tests/test_templates.py adds lifecycle/security coverage. After committing/pushing, run git pull --ff-only and bash scripts/build-server.sh in /opt/folio, then sudo systemctl restart folio-api. Hard-refresh. No database migration or worker restart required.


## Sidebar bottom actions (frontend only)

Changed source: frontend/main.tsx, frontend/i18n.tsx and frontend/style.css. Commit/push, pull on server and run bash scripts/build-server.sh. Hard-refresh. No additional service restart required for this UI change.


## Filename encoding normalization (backend)

Changed: backend/filenames.py, backend/store.py and backend/app.py. After commit/push and git pull --ff-only in /opt/folio, restart with sudo systemctl restart folio-api folio-worker and reload the browser. Existing project names and source filenames normalize when read; original PDFs and storage paths are unchanged. Previously generated exports retain their stored download names; regenerate for a corrected export name. No database migration required.


## Project sorting and date groups (frontend only)

Changed source: frontend/main.tsx, frontend/style.css and frontend/tr.json. Commit/push, pull and run bash scripts/build-server.sh, then hard-refresh. Uses existing created/updated metadata; no backend changes.


## Project last-updated fix (frontend + API)

Changed: frontend/main.tsx and backend/app.py; regression test tests/test_project_updates.py. After committing/pushing: git pull --ff-only, bash scripts/build-server.sh, sudo systemctl restart folio-api, then hard-refresh. Existing timestamps cannot be reconstructed; this prevents future changes caused only by opening projects.


## Single current output per project (frontend + API + worker)

Changed: frontend/main.tsx, backend/app.py, backend/worker.py, and new backend/retention.py. After commit/push, run git pull --ff-only and bash scripts/build-server.sh in /opt/folio, then sudo systemctl restart folio-api folio-worker. Hard-refresh.

The worker consolidates existing export histories on startup: older generated PDFs/manifests are permanently removed, retaining the newest completed output and any current attempt. Original uploads and calibration sheets remain. A failed/cancelled rebuild keeps the last usable output. No database migration required.


## In-app Job log (frontend + API + worker)

Changed: backend/store.py, backend/app.py, backend/worker.py; new backend/job_logs.py; frontend/main.tsx, frontend/tr.json, frontend/style.css; new frontend/JobLog.tsx. After commit/push, run git pull --ff-only, bash scripts/build-server.sh, and sudo systemctl restart folio-api folio-worker in /opt/folio. Hard-refresh.

The job_events table/index is created automatically at startup. Open Job log in the footer after generation. Previous generic failures have no captured traceback; regenerate after deployment to record the cause. This dialog shows job-scoped sanitized diagnostics, not unrestricted server log files. Logs follow job retention.


## Inline layout warnings (frontend only)

Changed: frontend/main.tsx and frontend/style.css. Commit/push, pull and run bash scripts/build-server.sh, then hard-refresh. No service restart required for this UI change.


## PrintReady branding

The app is now PrintReady; the existing logo is unchanged. Rebuild the frontend and restart folio-api and folio-worker after pulling the update. New exports use `<BookName>_PrintReady_IMPOSITION.pdf`; existing exports retain their saved filenames until regenerated. Deployment paths and service names are unchanged.

## Structural warning exports

Rebuild the frontend and restart folio-api and folio-worker. Syntax warnings no longer block completed output; diagnostics remain in Job log and the manifest, and the UI warns that the result may be broken. Regenerate previously failed jobs. Fatal processing and geometry errors still block export.

## Mixed trim uploads

Rebuild frontend and restart folio-api and folio-worker. Previously rejected mixed-size PDFs can be uploaded again. Largest page dimensions define the common layout, with smaller pages centred without scaling and an explicit warning.

## Passive metadata and upload errors
Pull all backend/frontend files including backend/pdf_safety.py, rebuild, and restart folio-api and folio-worker. Retry previously rejected uploads. C2PA metadata and opening-view settings are accepted with warnings and omitted from output. Other attachments and executable actions remain blocked. Upload errors now open a dialog.

## Printer-controlled quantities

Rebuild and restart both services. Regenerate existing projects to use the new quantity behavior; already completed PDFs remain unchanged. Multi-Up fills the selected grid with complete books; other workflows generate a single set. Old saved copy counts are accepted but ignored. Set repetitions on the printer using collated complete PDF sets.

### Two-booklet Saddle Stitch
Select this workflow for two identical booklets in a fixed 2 x 2 grid. Upright pages are cut into top/bottom piles; rotated pages into left/right piles. Keep signatures separate, then nest, fold and stitch each pile. A complete collated PDF set produces two books. Rebuild the frontend and restart both folio services after deployment.
