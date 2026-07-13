#!/usr/bin/env bash
set -euo pipefail

usage() {
  cat <<'USAGE'
Usage:
  scripts/build_wydcode_package.sh [--version <semver>] [--out-dir <path>] [--source-ref <git-ref>]

Build the public npm package identity, wydcode, from the canonical Socra
Harness source tree. The generated package is disposable; edit the canonical
tree first, then rebuild.
USAGE
}

VERSION="0.4.2"
SOURCE_REF="WORKTREE"
OUT_DIR=""

while [[ $# -gt 0 ]]; do
  case "$1" in
    --version)
      VERSION="${2:?--version requires a value}"
      shift 2
      ;;
    --out-dir)
      OUT_DIR="${2:?--out-dir requires a value}"
      shift 2
      ;;
    --source-ref)
      SOURCE_REF="${2:?--source-ref requires a value}"
      shift 2
      ;;
    -h|--help)
      usage
      exit 0
      ;;
    *)
      echo "Unknown argument: $1" >&2
      usage >&2
      exit 2
      ;;
  esac
done

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
OUT_DIR="${OUT_DIR:-$REPO_ROOT/dist/wydcode-package}"
if [[ "$OUT_DIR" != /* ]]; then
  OUT_DIR="$REPO_ROOT/$OUT_DIR"
fi
TEMP_ROOT="${TMPDIR:-/tmp}"

if [[ "$SOURCE_REF" == "WORKTREE" ]]; then
  SOURCE_COMMIT="$(git -C "$REPO_ROOT" rev-parse HEAD)"
  SOURCE_STATUS="clean"
  if [[ -n "$(git -C "$REPO_ROOT" status --short)" ]]; then
    SOURCE_STATUS="dirty"
    SOURCE_COMMIT="${SOURCE_COMMIT}+worktree"
  fi
  SOURCE_DIR="$REPO_ROOT"
else
  SOURCE_COMMIT="$(git -C "$REPO_ROOT" rev-parse "$SOURCE_REF^{commit}")"
  SOURCE_STATUS="clean"
  SOURCE_DIR="$(mktemp -d "$TEMP_ROOT/wydcode-source.XXXXXX")"
  trap 'rm -rf "$SOURCE_DIR"' EXIT
  git -C "$REPO_ROOT" archive "$SOURCE_COMMIT" | tar -x -C "$SOURCE_DIR"
fi

mkdir -p "$OUT_DIR"

find "$OUT_DIR" -mindepth 1 -maxdepth 1 \
  ! -name '.mumpix' \
  ! -name 'wydcode-*.tgz' \
  ! -name 'code-pix-*.tgz' \
  ! -name 'sigil-*.tgz' \
  -exec rm -rf {} +

mkdir -p \
  "$OUT_DIR/bin" \
  "$OUT_DIR/docs" \
  "$OUT_DIR/examples" \
  "$OUT_DIR/fixtures" \
  "$OUT_DIR/scripts" \
  "$OUT_DIR/socra_harness"

cp "$SOURCE_DIR/bin/socra-harness.js" "$OUT_DIR/bin/wydcode.js"
cp "$SOURCE_DIR/LICENSE" "$OUT_DIR/LICENSE"
cp "$SOURCE_DIR/NOTICE" "$OUT_DIR/NOTICE"
cp "$SOURCE_DIR/README.md" "$OUT_DIR/README.md"
cp "$SOURCE_DIR/SECURITY.md" "$OUT_DIR/SECURITY.md"
cp "$SOURCE_DIR/TRADEMARKS.md" "$OUT_DIR/TRADEMARKS.md"
cp "$SOURCE_DIR/pyproject.toml" "$OUT_DIR/pyproject.toml"
cp -R "$SOURCE_DIR/docs/." "$OUT_DIR/docs/"
cp -R "$SOURCE_DIR/examples/." "$OUT_DIR/examples/"
cp -R "$SOURCE_DIR/fixtures/." "$OUT_DIR/fixtures/"
cp -R "$SOURCE_DIR/scripts/." "$OUT_DIR/scripts/"
cp -R "$SOURCE_DIR/socra_harness/." "$OUT_DIR/socra_harness/"

python3 "$SCRIPT_DIR/render_wydcode_package.py" \
  --package-dir "$OUT_DIR" \
  --version "$VERSION" \
  --source-commit "$SOURCE_COMMIT" \
  --source-status "$SOURCE_STATUS"

npm pack "$OUT_DIR" --pack-destination "$OUT_DIR" --cache "$TEMP_ROOT/wydcode-npm-cache"

echo "Built wydcode@$VERSION from $SOURCE_COMMIT into $OUT_DIR"
