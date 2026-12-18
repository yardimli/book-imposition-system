# PrintReady Imposition Service — Ubuntu deployment and server-side builds

Public URL: https://thelastparagraph.com/book-imposition-system/

## Keep three directories separate

- `/opt/folio`: source, build dependencies, Python `.venv` and private `.env`.
- `/var/www/thelastparagraph/book-imposition-system`: only generated HTML, `assets/`, sample PDF and `api.php`.
- `/var/lib/folio`: private SQLite database, uploaded books and exports. MariaDB is not used.

Upload source to `/opt/folio`, including backend, frontend, scripts, package.json, package-lock.json, tsconfig.json, vite.config.js, requirements files, api.php and sample-interior.pdf. Tests and documentation are optional. Exclude Windows `.venv`, node_modules, .local, caches, generated dist/assets, and your local `.env`. Never upload the entire source or credentials into the public directory.

## Install dependencies

Use Python 3.12 or newer and Node.js 24 LTS (minimum Node 22.13 for current PDF.js). Install Node/npm through your preferred maintained distribution. These commands assume Apache and your site's PHP handler are already installed:

```bash
sudo apt update
sudo apt install curl ca-certificates php-curl fonts-dejavu-core
sudo a2enmod headers
id folio >/dev/null 2>&1 || sudo useradd --system --home /var/lib/folio --shell /usr/sbin/nologin folio
sudo install -d -o folio -g folio -m 0700 /var/lib/folio
sudo install -d -o "$(id -un)" -g folio -m 0755 /opt/folio
sudo install -d -o "$(id -un)" -g www-data -m 0755 /var/www/thelastparagraph/book-imposition-system
```

Create the account/directories only on first installation; preserve existing data and appropriate ownership on upgrades. Upload source as the deployment account. Do not run npm as root. Source and `.venv` must be readable/executable by `folio` but not writable by it.

```bash
cd /opt/folio
umask 022
mkdir -p .tools .python
curl -LsSf https://astral.sh/uv/install.sh -o /tmp/folio-uv-install.sh
env UV_INSTALL_DIR=/opt/folio/.tools UV_NO_MODIFY_PATH=1 sh /tmp/folio-uv-install.sh
export UV_PYTHON_INSTALL_DIR=/opt/folio/.python
.tools/uv python install 3.12
.tools/uv venv --python 3.12 --seed .venv
.venv/bin/python -m pip install -r requirements-lock.txt
.venv/bin/python scripts/configure-auth.py --origin https://thelastparagraph.com
sudo chown "$(id -un):folio" /opt/folio/.env
sudo chmod 0640 /opt/folio/.env
```

These Python setup commands are for a **new installation**. On an existing working server follow [UPGRADE-v0.2.md](UPGRADE-v0.2.md) instead; keep its `.venv` and `.python`. Run uv, pip and npm as the deployment account, never through sudo. The private runtime path avoids both the Ubuntu 22.04 mixed-package Python problem and an interpreter hidden under `/root`. Confirm service access with:

```bash
sudo -u folio /opt/folio/.venv/bin/python -c "import fastapi, uvicorn, pikepdf, dotenv, reportlab; print('Service access OK')"
```

The uv directory overrides are documented in [installer options](https://docs.astral.sh/uv/configuration/installer/) and [Python storage](https://docs.astral.sh/uv/reference/storage/). Do not replace Ubuntu's system Python or loosen `/root` permissions. If `/opt/folio` is currently root-owned, repair deployment ownership deliberately before these steps; keep `.env` restricted to deployment user and `folio` group.

The setup script creates random credentials and never overwrites an existing `.env`. Open `/opt/folio/.env` with your editor to retrieve or change the password. It contains:

```dotenv
FOLIO_USERNAME='admin'
FOLIO_PASSWORD='your-private-password-at-least-12-characters'
FOLIO_SESSION_SECRET='a-separate-random-secret-at-least-32-characters'
FOLIO_ORIGIN='https://thelastparagraph.com'
FOLIO_COOKIE_PATH='/book-imposition-system/'
```

Use the generated secret, not the example text. The services set the private data directory. Environment variables take precedence over `.env`. Do not copy your Windows credentials to the server. Restart `folio-api` after changing credentials; password/secret changes invalidate existing sessions. All password holders share the same projects.

## Publish the frontend and gateway

```bash
cd /opt/folio
bash scripts/build-server.sh
install -m 0644 api.php /var/www/thelastparagraph/book-imposition-system/api.php
```

The build installs locked npm dependencies and runs the TypeScript check and production build. It publishes assets before replacing the entry page. It preserves the PHP gateway; copy the updated gateway explicitly as above, including when upgrading to this authentication release. Do not retain the old `REMOTE_USER` gateway patch from earlier instructions: the current gateway forwards cookies and CSRF headers to backend-enforced authentication. Existing Apache Basic auth may remain as an optional extra layer.

Future frontend builds use the same command. No Apache restart is needed for static updates. Never copy `.env`, source or `.venv` into the public folder.

## Apache configuration

Inside the existing HTTPS virtual host, use this directory configuration. No Alias is needed if the folder is already under the site's DocumentRoot. Keep your existing TLS certificate and PHP execution configuration.

```apache
<Directory /var/www/thelastparagraph/book-imposition-system>
    Options -Indexes
    AllowOverride None
    DirectoryIndex index.html
    Require all granted
    LimitRequestBody 209715200
    <FilesMatch "^\.">
        Require all denied
    </FilesMatch>
    Header always set X-Content-Type-Options "nosniff"
    Header always set X-Frame-Options "DENY"
    Header always set Referrer-Policy "no-referrer"
    Header always set Content-Security-Policy "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; worker-src 'self' blob:; img-src 'self' data: blob:; font-src 'self' data:; connect-src 'self'; object-src 'none'; frame-ancestors 'none'; base-uri 'self'; form-action 'self'"
</Directory>
```

`Require all granted` allows the public login page; private API data still requires a backend session. The supplied source-root `.htaccess` protects local development, but is not used by this production configuration. The public folder must contain only published files. Redirect HTTP to HTTPS using your site's existing configuration. PHP request execution and proxy timeouts should allow up to 240 seconds for uploads and inspection. The raw PDF upload limit is 200 MB. Verify PHP cURL is enabled for the actual Apache/FPM PHP version.

```bash
sudo apachectl configtest
sudo systemctl reload apache2
```

## Run the API and worker as restricted services

```bash
sudo install -m 0644 scripts/folio-api.service /etc/systemd/system/folio-api.service
sudo install -m 0644 scripts/folio-worker.service /etc/systemd/system/folio-worker.service
sudo systemctl daemon-reload
sudo systemctl enable --now folio-api folio-worker
sudo systemctl status folio-api folio-worker
```

Run exactly one API process and one worker in this release. The API listens only on `127.0.0.1:8765`. Keep that port closed externally. Services can write only to `/var/lib/folio` plus private temporary directories; the worker cannot open IP sockets or read `.env`. Each service has a 3 GB memory ceiling; PDF children additionally have 2 GB address-space and 120-second CPU limits. Inspection times out after 90 seconds; exports after 180 seconds. Review the limits against available server memory and representative books. These restrictions require testing on your actual Ubuntu installation.

## Check the installation

1. Visit the HTTPS URL: the password screen must appear; log in using the private `.env` password.
2. In a private browser window, this URL must return HTTP 401 and reveal no projects:
   `https://thelastparagraph.com/book-imposition-system/api.php?path=/api/projects`
3. `https://thelastparagraph.com/book-imposition-system/.env` must return 403 or 404, never a file.
4. Upload a sample, generate an export, download it, then log out. Private download links must stop working after logout.
5. Check `sudo journalctl -u folio-api -u folio-worker` if services fail. Keep logs private.

For a credential-free local service check:

```bash
curl http://127.0.0.1:8765/api/auth/session
```

It should report `configured: true` and `authenticated: false`. `/api/health` now requires login.

## Updates and backups

Wait for exports to finish. Back up the database consistently together with PDFs before upgrading. Upload changed source to `/opt/folio`, install updated Python requirements, build/publish frontend changes, copy updated `api.php`, then:

```bash
sudo systemctl restart folio-api folio-worker
```

Restarting during an export marks it failed; retained source can be retried. Preserve `/opt/folio/.env` and `/var/lib/folio`. Projects remain until explicitly deleted; backup retention is separate. Rotate the session secret after restoring a backup.

See SECURITY.md for known boundaries. The actual Ubuntu server has not been accessed or tested in this session. PDF/X certification and physical Fiery acceptance remain pending.

## Login username

Set `FOLIO_USERNAME=admin` in the private `.env` file. If omitted, the server defaults to `admin`. The login form starts with `admin`; enter your configured username if changed. Usernames are case-sensitive and limited to 64 characters. Restart the API after editing credentials. Changing the username also invalidates existing sessions. This remains a single shared account.

## v0.2 calibration fonts

Install `fonts-dejavu-core` for embedded Unicode English/Turkish calibration labels. An administrator may instead set `FOLIO_FONT_FILE` in the private `.env` to an absolute, service-readable TrueType font path. Restart the API after changing it. This does not alter source-book fonts or colors. The display name is PrintReady Imposition Service; service IDs, paths and FOLIO_* variables deliberately remain compatible.

### Optional setup assistant

Set OPENROUTER_API_KEY and OPENROUTER_MODEL in the private /opt/folio/.env. Use the full provider/model ID of a model supporting JSON object responses. Keep the key out of the public directory and frontend. The API needs outbound HTTPS to openrouter.ai. Install the updated requirements, rebuild the frontend and restart folio-api. On startup SQLite creates the chat table automatically. No worker restart is needed for chat alone.

Each submission sends the project name, current settings, layout measurements, numeric PDF inspection summary, message and up to four previous exchanges to OpenRouter and the selected model provider. The original PDF stays local. The optional visual check shares sample images as described below. The last four exchanges are shared within the project and removed when the project is deleted. Chat edits go through Setup autosave. Generate again to update a previously exported PDF.

### Duplex text alignment

Install requirements-lock.txt in the API virtual environment (including pypdfium2 and Pillow), rebuild the frontend and restart folio-api. OPENROUTER_VISION_MODEL optionally overrides OPENROUTER_MODEL for requests with images. Use an image-capable model supporting JSON responses.

Ask the setup assistant to align front and back text. On demand, it samples up to 20 distinct physical page pairs. The private project folder caches numeric body bounds in text-bounds-v1.json. The original file stays unchanged. Automatic correction uses a single global back offset, requires at least three consistent measurements covering at least half the sample, and respects normal fit validation. Check the sample overlay and print a physical proof. Regenerate the production PDF to use the new settings.

Image sharing starts checked each time the setup chat opens. While checked, each message shares a sample front, back, mirrored overlay and diagram with OpenRouter and its provider. Uncheck it to keep images local for the rest of the open chat. The images may include readable book content. Vision provides qualitative feedback on scans or illustrations. It cannot authorize a precise automatic offset without reliable text measurements. The overlay in chat is temporary.
