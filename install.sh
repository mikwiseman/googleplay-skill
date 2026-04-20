#!/bin/bash
# Install googleplay-skill into the current project.
# Usage: curl -fsSL https://raw.githubusercontent.com/mikwiseman/googleplay-skill/main/install.sh | bash

set -e

REPO="https://raw.githubusercontent.com/mikwiseman/googleplay-skill/main"

mkdir -p .claude/commands scripts

echo "Downloading googleplay skill..."
curl -fsSL "$REPO/.claude/commands/googleplay.md" -o .claude/commands/googleplay.md

echo "Downloading preview script..."
curl -fsSL "$REPO/scripts/preview_googleplay.py" -o scripts/preview_googleplay.py
chmod +x scripts/preview_googleplay.py

echo ""
echo "Installed:"
echo "  .claude/commands/googleplay.md"
echo "  scripts/preview_googleplay.py"
echo ""
echo "IMPORTANT: Start a new Claude Code session to use the skill."
echo "Skills are loaded at startup — /googleplay won't work in the current session."
echo ""
echo "Usage (in a NEW Claude Code session):"
echo "  /googleplay             — full pipeline (zero to Google Play)"
echo "  /googleplay setup       — create fastlane/metadata/android structure"
echo "  /googleplay metadata    — generate Play metadata with SEO research"
echo "  /googleplay screenshots — capture + AI backgrounds + compose + export"
echo "  /googleplay preview     — generate HTML preview dashboard"
echo "  /googleplay upload      — upload to Google Play via fastlane supply"
echo "  /googleplay bump        — increment versionCode + versionName"
