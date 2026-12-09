#!/usr/bin/env python3
import json
import argparse
from pathlib import Path
import sys


def main():
    parser = argparse.ArgumentParser(
        description="Patch plugin.json run field (UTF-8 no BOM)"
    )
    parser.add_argument(
        "--plugin",
        default="dist/plugin.json",
        help="Path to plugin.json (default: dist/plugin.json)",
    )
    parser.add_argument(
        "--run",
        nargs="+",
        required=True,
        help="Program and arguments to write into plugin.json (e.g. plotune_ext.exe or ./plotune_ext)",
    )

    args = parser.parse_args()

    plugin_path = Path(args.plugin)

    if not plugin_path.exists():
        print(f"[ERROR] plugin.json not found: {plugin_path}")
        sys.exit(1)

    data = json.loads(plugin_path.read_text(encoding="utf-8"))

    data["run"] = args.run

    plugin_path.write_text(
        json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8"
    )

    print(f"[OK] Patched {plugin_path}")
    print(f"     run = {args.run}")


if __name__ == "__main__":
    main()
