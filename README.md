# googleplay-skill

A [Claude Code](https://docs.anthropic.com/en/docs/claude-code) skill that takes you from **zero to Google Play** — no fastlane setup required.

Point it at any native Android project and it generates the full `fastlane/metadata/android/` structure, writes metadata (with Exa SEO research), creates screenshots (Gemini Nano Banana 2 + Playwright + adb), builds an HTML preview, and uploads to Google Play Console via `fastlane supply`.

Sibling to [appstore-skill](https://github.com/mikwiseman/appstore-skill). Together they give you one-shot Apple + Google publishing from Claude Code.

## Modes

| Mode | What it does |
|------|-------------|
| `/googleplay` | Full pipeline — zero to Google Play |
| `/googleplay setup` | Create `fastlane/metadata/android/` from scratch + Fastfile with `supply` lane |
| `/googleplay metadata` | Generate metadata with Exa competitor/SEO research (smart-seeds from iOS fastlane if present) |
| `/googleplay screenshots` | Emulator capture + AI backgrounds + HTML compose + PNG export (phone / 7" tab / 10" tab) |
| `/googleplay preview` | HTML preview dashboard with all metadata and screenshots |
| `/googleplay upload` | Upload to Google Play via `fastlane supply` (pick track: internal/alpha/beta/production) |
| `/googleplay bump` | Increment `versionCode` and `versionName` in `app/build.gradle.kts` |

## Prerequisites

**Required:**
- macOS (Linux works too — `adb` + emulator are cross-platform; iOS-only steps don't apply here)
- Android SDK (install via [Google Android CLI](https://developer.android.com/tools/agents/android-cli): `android sdk install platforms/android-34 build-tools/34.0.0 emulator`)
- Java 17+ (Temurin recommended: `brew install --cask temurin`)
- [Claude Code](https://docs.anthropic.com/en/docs/claude-code) installed
- Python 3.9+

**Optional — each feature degrades gracefully without these:**

| Dependency | Used for | Without it |
|-----------|----------|------------|
| `GEMINI_API_KEY` | AI-generated backgrounds (Nano Banana 2) | CSS gradient backgrounds instead |
| `google-genai` + `Pillow` | Gemini image generation | Auto-installed if needed |
| `playwright` + Chromium | PNG export from HTML compositions | Auto-installed if needed |
| [Exa MCP](https://exa.ai) | Competitor/keyword SEO research | Metadata from codebase analysis only |
| [fastlane](https://fastlane.tools) | Upload via `supply` | Generate files locally, upload manually via Play Console |
| Git | Recent changes for release notes | Skips changelog analysis |

## Install

**Step 1** — Run from your Android project root:

```bash
curl -fsSL https://raw.githubusercontent.com/mikwiseman/googleplay-skill/main/install.sh | bash
```

**Step 2** — Start a new Claude Code session. Skills are loaded at startup, so `/googleplay` won't be available in an already-running session.

**Step 3** — Use the skill:

```
/googleplay
```

That's it. The skill auto-detects your Gradle project and walks you through everything.

## What it generates

```
your-app/
  fastlane/
    metadata/
      android/
        en-US/                      # Per-locale metadata
          title.txt                 #   30 chars
          short_description.txt     #   80 chars
          full_description.txt      #   4000 chars
          video.txt                 #   1 YouTube URL (optional)
          changelogs/
            42.txt                  #   500 chars, keyed by versionCode
          images/
            icon/
              default/
                icon.png            #   512x512 hi-res icon
            featureGraphic/
              default/
                featureGraphic.png  #   1024x500
            phoneScreenshots/
              default/
                1.png .. 8.png      #   9:16 or 16:9, 320-3840px
            sevenInchScreenshots/
              default/
                1.png .. 8.png      #   Optional
            tenInchScreenshots/
              default/
                1.png .. 8.png      #   Optional
        ru-RU/                      # Additional locales
        de-DE/
    Appfile                         # package_name + json_key_file
    Fastfile                        # supply lane (per-track upload)
    supply_config.json              # track, release_status, rollout
  scripts/
    preview_googleplay.py           # self-contained HTML dashboard generator
  build/
    googleplay_preview.html         # generated dashboard
    backgrounds/                    # AI-generated backgrounds per screen
    compositions/                   # HTML compositions pre-export
```

## Service account setup

Google Play Console auth uses a **service account JSON key**, not OAuth. One-time setup:

1. Open [Google Play Console → Setup → API access](https://play.google.com/console/developers/api-access)
2. Link a Google Cloud project (create one if needed)
3. Create a service account with role **Release Manager** or **Admin**
4. Generate a JSON key, download it
5. Save it to `~/.google-play/service-account.json` (preferred) — the skill picks it up automatically
6. In Play Console, **grant the service account access to your app** under Users and permissions

The upload mode walks you through this interactively if it's not set up.

## Smart seeding from iOS

If `fastlane/metadata/en-US/description.txt` (iOS App Store) already exists when `/googleplay metadata` runs, the skill reads it as a reference and adapts it to Play limits (title 30, short_description 80, full_description 4000) for the same locale. You don't maintain two copies by hand — write once in iOS, sync here.

## Relationship to Google's Android CLI

Google's [Android CLI](https://developer.android.com/tools/agents/android-cli) handles SDK, emulator, deployment, and dev-time skills (AGP upgrades, Compose migration, R8 analysis). It does **not** cover Play Console metadata, screenshots, or release submission — that's this skill's scope.

The two work together: use `android` for build/emulator/SDK operations, `/googleplay` for store publishing.

## License

MIT
