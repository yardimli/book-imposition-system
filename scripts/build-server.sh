#!/usr/bin/env bash
# Build from private source; publish only frontend assets into Apache's web root.
set -Eeuo pipefail
umask 022

SOURCE_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd -P)"
PUBLIC_DIR="${1:-/var/www/thelastparagraph/book-imposition-system}"

command -v node >/dev/null || { echo 'Install Node.js 24 LTS (or Node.js >=22.13) first.' >&2; exit 1; }
command -v npm >/dev/null || { echo 'npm is required.' >&2; exit 1; }
node -e 'const [major,minor]=process.versions.node.split(".").map(Number); if(major<22 || (major===22 && minor<13)){console.error("Node.js >=22.13 is required; Node.js 24 LTS is recommended.");process.exit(1)}'
command -v flock >/dev/null || { echo 'Install util-linux for flock.' >&2; exit 1; }
[[ "$PUBLIC_DIR" = /* ]] || { echo 'The public directory must be an absolute path.' >&2; exit 1; }
PUBLIC_DIR="$(realpath -m -- "$PUBLIC_DIR")"
[[ "$PUBLIC_DIR" != / && "$PUBLIC_DIR" != "$SOURCE_DIR" && "$PUBLIC_DIR" != "$SOURCE_DIR/"* ]] || {
    echo 'Use a separate public directory, outside the application source.' >&2; exit 1;
}
[[ -d "$PUBLIC_DIR" && -w "$PUBLIC_DIR" ]] || {
    echo "Create $PUBLIC_DIR and grant your deployment account write access first." >&2; exit 1;
}
cd -- "$SOURCE_DIR"
exec 9>.folio-build.lock
flock -n 9 || { echo 'Another build is already running.' >&2; exit 1; }

echo 'Installing locked dependencies and building the frontend...'
npm ci --include=dev
npm run build
[[ -s dist/index.html && -d dist/assets ]] || { echo 'Build output is incomplete.' >&2; exit 1; }

# Publish content-hashed assets before switching the entry page. Keep old assets
# so browsers already running the previous release continue to work.
mkdir -p -- "$PUBLIC_DIR/assets"
cp -R -- dist/assets/. "$PUBLIC_DIR/assets/"
if [[ -f sample-interior.pdf ]]; then
    install -m 0644 -- sample-interior.pdf "$PUBLIC_DIR/sample-interior.pdf"
fi
TEMP_INDEX="$(mktemp "$PUBLIC_DIR/.folio-index.XXXXXX")"
trap 'if [[ -n "${TEMP_INDEX:-}" ]]; then rm -f -- "$TEMP_INDEX"; fi' EXIT
install -m 0644 -- dist/index.html "$TEMP_INDEX"
mv -f -- "$TEMP_INDEX" "$PUBLIC_DIR/index.html"
TEMP_INDEX=''

echo "Published frontend to $PUBLIC_DIR"
echo 'PHP gateway, authentication, private data and Python services were not changed.'
if [[ ! -f "$PUBLIC_DIR/api.php" ]]; then
    echo 'First install: deploy api.php and configure authenticated Apache access as described in DEPLOY-UBUNTU.md.'
fi
echo 'Open https://thelastparagraph.com/book-imposition-system/'
