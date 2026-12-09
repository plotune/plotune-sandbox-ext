#!/bin/bash
set -e

echo "=================================================="
echo "Plotune Sandbox Extension Builder (Linux / onedir)"
echo "=================================================="

APP_NAME="plotune_sandbox_ext"
ARCHIVE_NAME="plotune-sandbox-ext-linux-x86_64.tar.gz"
DIST_DIR="dist"
HISTORY_DIR="$DIST_DIR/history"
VENV_DIR="..venv"

# --------------------------------------------------
# Virtual environment
# --------------------------------------------------
if [ ! -d "$VENV_DIR" ]; then
    echo "Creating virtual environment..."
    python3 -m venv "$VENV_DIR"
fi

source "$VENV_DIR/bin/activate"

# --------------------------------------------------
# Dependencies
# --------------------------------------------------
pip install --upgrade pip
[ -f requirements.txt ] && pip install -r requirements.txt
pip show pyinstaller >/dev/null 2>&1 || pip install pyinstaller

# --------------------------------------------------
# History
# --------------------------------------------------
mkdir -p "$HISTORY_DIR"
if [ -f "$DIST_DIR/$ARCHIVE_NAME" ]; then
    mv "$DIST_DIR/$ARCHIVE_NAME" \
       "$HISTORY_DIR/${ARCHIVE_NAME}_$(date +%Y%m%d_%H%M%S)"
fi

# --------------------------------------------------
# Build (onedir)
# --------------------------------------------------
pyinstaller \
  --name "$APP_NAME" \
  --onedir \
  --noconfirm \
  src/main.py

chmod +x "$DIST_DIR/$APP_NAME/$APP_NAME"

# --------------------------------------------------
# Prepare flat dist (FULL onedir content)
# --------------------------------------------------
echo "Preparing flat dist layout (full onedir)..."

FLAT_DIR="$DIST_DIR/_flat"
rm -rf "$FLAT_DIR"
mkdir -p "$FLAT_DIR"

# copy EVERYTHING from onedir output
cp -a "$DIST_DIR/$APP_NAME/." "$FLAT_DIR/"

# copy plugin.json to root
cp plugin.json "$FLAT_DIR/plugin.json"

# --------------------------------------------------
# plugin.json (shared patch script)
# --------------------------------------------------
python scripts/patch_plugin.py \
  --plugin "$FLAT_DIR/plugin.json" \
  --run "./$APP_NAME"

# --------------------------------------------------
# Package (CONTENT, not folder)
# --------------------------------------------------
cd "$FLAT_DIR"
tar -czf "../$ARCHIVE_NAME" .
cd ..

sha256sum "$ARCHIVE_NAME" > "$ARCHIVE_NAME.sha256"

rm -rf "$FLAT_DIR"

echo "=================================================="
echo "Linux build completed successfully"
echo "=================================================="
