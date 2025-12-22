#!/bin/bash
set -e

echo "=================================================="
echo "Plotune Sandbox Extension Builder (Linux)"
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
    "$VENV_DIR/bin/python" -m ensurepip --upgrade
fi

source "$VENV_DIR/bin/activate"

# --------------------------------------------------
# Dependencies
# --------------------------------------------------
pip install --upgrade pip
[ -f requirements.txt ] && pip install -r requirements.txt

python - << 'EOF'
try:
    import PyInstaller
except ImportError:
    import subprocess, sys
    subprocess.check_call([sys.executable, "-m", "pip", "install", "pyinstaller"])
EOF

# --------------------------------------------------
# History
# --------------------------------------------------
mkdir -p "$HISTORY_DIR"
[ -f "$DIST_DIR/$ARCHIVE_NAME" ] && \
    mv "$DIST_DIR/$ARCHIVE_NAME" "$HISTORY_DIR/${ARCHIVE_NAME}_$(date +%Y%m%d_%H%M%S)"

# --------------------------------------------------
# Build
# --------------------------------------------------
pyinstaller \
  --name "$APP_NAME" \
  --onedir \
  --noconfirm \
  src/main.py

chmod +x "$DIST_DIR/$APP_NAME/$APP_NAME"

# --------------------------------------------------
# plugin.json
# --------------------------------------------------
cp plugin.json "$DIST_DIR/$APP_NAME/plugin.json"

python - << 'EOF'
import json
from pathlib import Path

p = Path("dist/plotune_sandbox_ext/plugin.json")
data = json.loads(p.read_text())
data["cmd"] = ["./plotune_sandbox_ext"]
p.write_text(json.dumps(data, indent=4), encoding="utf-8")
EOF

# --------------------------------------------------
# Package
# --------------------------------------------------
cd "$DIST_DIR"
tar -czf "$ARCHIVE_NAME" "$APP_NAME"
sha256sum "$ARCHIVE_NAME" > "$ARCHIVE_NAME.sha256"
cd ..

echo "=================================================="
echo "Linux build completed successfully"
echo "=================================================="
