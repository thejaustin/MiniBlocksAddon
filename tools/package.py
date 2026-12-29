#!/usr/bin/env python3
"""Packaging script for MiniBlocks Addon.

Generates all add-on assets, packages them into .mcpack and .mcaddon bundles
in dist/, and synchronizes them to /storage/emulated/0/Download/ on Android.
"""

import argparse
import os
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO, "tools"))

from generate_addon import package_addon

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Package Mini Blocks Add-on (.mcpack / .mcaddon).")
    parser.add_argument("--beta", action="store_true", help="Build a side-by-side Beta package with distinct UUIDs.")
    parser.add_argument("--label", default=None, help="Custom Beta version label (e.g. 2.9.2-beta.1).")
    args = parser.parse_args()
    package_addon(channel="beta" if args.beta else "stable", beta_label=args.label)
