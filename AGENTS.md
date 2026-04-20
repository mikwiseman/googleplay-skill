# googleplay-skill

Claude Code skill that takes an Android project from zero to Google Play. Generates fastlane `supply` structure, metadata (with Exa SEO research), screenshots (Gemini + Playwright + adb), HTML preview, and uploads to Google Play Console.

## Modes

- `/googleplay` -- full pipeline
- `/googleplay setup` -- create fastlane/metadata/android directory structure
- `/googleplay metadata` -- generate metadata with SEO research
- `/googleplay screenshots` -- emulator capture + AI backgrounds + compose
- `/googleplay preview` -- HTML dashboard with all metadata and screenshots
- `/googleplay upload` -- upload to Google Play via fastlane supply
- `/googleplay bump` -- increment versionCode / versionName in build.gradle.kts

## Structure

- `install.sh` -- curl-pipe installer, copies skill + preview script into user's project
- `scripts/` -- preview dashboard generator (Python)
- `LICENSE` -- MIT

## Key Details

- macOS with Android SDK + Java 17+ + Python 3.9+ required
- Google Android CLI (`android`) recommended for SDK/emulator management
- Optional: GEMINI_API_KEY, Exa MCP, fastlane CLI, Playwright
- Each optional dep degrades gracefully when absent
- Play Console service account JSON at `~/.google-play/service-account.json` (or per-project override)
- Smart seeding: if iOS `fastlane/metadata/` already exists, reads it as reference for descriptions/URLs/copyright
- Idempotent -- never overwrites existing fastlane metadata files
- Release tracks: internal, alpha, beta, production

## Character Limits (Google Play, 2026)

| Field | Limit |
|---|---|
| title | 30 |
| short_description | 80 |
| full_description | 4000 |
| changelogs/{versionCode}.txt | 500 |
| video URL | 1 YouTube URL |

## Required Assets

| Asset | Size | Required |
|---|---|---|
| Hi-res icon | 512x512 PNG | Yes |
| Feature graphic | 1024x500 JPG/PNG | Yes |
| Phone screenshots | 16:9 or 9:16, 320-3840px | Min 2, max 8 |
| 7" tablet | Same ratio rules | Optional |
| 10" tablet | Same ratio rules | Optional |
