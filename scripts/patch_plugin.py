#!/usr/bin/env python3
import json
import argparse
from pathlib import Path
import sys


def main():
    parser = argparse.ArgumentParser(
        description="Patch plugin.json cmd field (UTF-8 no BOM)"
    )
    parser.add_argument(
        "--plugin",
        default="dist/plugin.json",
        help="Path to plugin.json (default: dist/plugin.json)"
    )
    parser.add_argument(
        "--cmd",
        nargs="+",
        required=True,
        help="Command array to write into plugin.json (e.g. plotune_ext.exe or ./plotune_ext)"
    )

    args = parser.parse_args()

    plugin_path = Path(args.plugin)

    if not plugin_path.exists():
        print(f"[ERROR] plugin.json not found: {plugin_path}")
        sys.exit(1)

    data = json.loads(plugin_path.read_text(encoding="utf-8"))

    data["cmd"] = args.cmd

    plugin_path.write_text(
        json.dumps(data, indent=2, ensure_ascii=False),
        encoding="utf-8"
    )

    print(f"[OK] Patched {plugin_path}")
    print(f"     cmd = {args.cmd}")


if __name__ == "__main__":
    main()
