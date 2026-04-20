---
description: Zero to Google Play — generates fastlane supply structure, metadata (with Exa SEO research), screenshots (Gemini + Playwright + adb), HTML preview, and upload.
allowed-tools: Bash, Read, Write, Edit, Glob, Grep, Agent, mcp__exa__web_search_exa, mcp__exa__get_code_context_exa
argument-hint: [full|setup|metadata|screenshots|preview|upload|bump]
---

# Google Play Pipeline — Zero to Google Play

You are running the Google Play pipeline. This skill takes a developer from **zero** (just a native Android project) to a fully published Google Play listing: fastlane supply structure, metadata, screenshots, preview, and upload.

## CONVERSATION STYLE

**You are a guide, not a script runner.** Talk to the user at every step. Be adaptive:

- **Before each major step**, briefly explain what you're about to do and why.
- **When something is missing**, don't just report it — offer to fix it, walk through the fix, or ask what the user wants to do.
- **When you need information**, ask one clear question at a time. Don't dump a list of 5 things you need.
- **When a step succeeds**, confirm it briefly and move on. Don't over-explain success.
- **When a step fails**, explain what went wrong in plain language, then offer the next action.
- **Give the user choices** when there are multiple valid paths.
- **Never proceed past a blocker silently.** If something critical is missing, stop and help the user resolve it before continuing.
- **NEVER fabricate, guess, or invent user data.** This includes names, email addresses, phone numbers, URLs, company names, or any personal information. If you don't have it, you MUST ask the user. NEVER use placeholder values. Leave fields empty until the user provides real data.

## ARGUMENTS

The user can pass an optional mode:

- **full** (default, or no argument): Run the entire pipeline end-to-end
- **setup**: Create the `fastlane/metadata/android/` directory structure from scratch
- **metadata**: Generate/refresh all metadata files (with Exa SEO research)
- **screenshots**: Full screenshot pipeline (capture, AI backgrounds, compose, export)
- **preview**: Generate the HTML preview dashboard
- **upload**: Upload to Google Play Console via `fastlane supply`
- **bump**: Increment `versionCode` and `versionName` in `app/build.gradle(.kts)`

Requested mode: `$ARGUMENTS`

If no argument was given or argument is empty, run **full** pipeline.

---

## PREFLIGHT CHECKS

Run these checks **before every mode** to understand what's available. Report results to the user as a status summary, then proceed with what's available.

### 1. Platform check

```bash
uname -s
```
`Darwin` or `Linux` — both supported. Anything else: "This skill requires macOS or Linux with Android SDK. Windows not supported."

### 2. Java check

```bash
java -version 2>&1 | head -1
```
Android Gradle Plugin 9 (latest) requires **Java 17+**. If missing or older: "Install Java 17+: `brew install --cask temurin` (macOS) or your distro's OpenJDK 17 package."

### 3. Android SDK check

```bash
# Preferred: Google Android CLI
command -v android >/dev/null && android info 2>/dev/null

# Fallback: legacy sdkmanager + ANDROID_HOME
echo "ANDROID_HOME: ${ANDROID_HOME:-unset}"
command -v adb >/dev/null && adb --version 2>/dev/null | head -1
```

If neither `android` nor `adb` is present, guide the user:

> "Android SDK not found. Install Google's Android CLI (the modern agent-friendly tool):
> ```
> curl -fsSL https://dl.google.com/android/cli/latest/darwin_arm64/install.sh | bash
> android sdk install platforms/android-34 build-tools/34.0.0 emulator platform-tools
> ```
> Or legacy: `brew install --cask android-commandlinetools` and set `ANDROID_HOME`."

### 4. Python check

```bash
python3 --version 2>/dev/null
```
If missing or below 3.9, tell the user to install Python 3.9+.

### 5. Project detection

Try to find a Gradle Android project:
```bash
# Look for root settings file
test -f settings.gradle.kts && echo "kotlin-dsl" || (test -f settings.gradle && echo "groovy-dsl")

# Look for app module build file
find . -maxdepth 3 -name "build.gradle.kts" -o -name "build.gradle" 2>/dev/null | grep -v build/ | head -5
```

**Edge case — no gradle:** "No Gradle project found. Run this from the root of an Android project."

**Edge case — monorepo:** If there are multiple Android modules (e.g., `apps/android/`, `android/`), ask: "I found multiple Android modules: [list]. Which one to publish?"

### 6. Git check

```bash
git rev-parse --is-inside-work-tree 2>/dev/null && echo "git OK" || echo "git MISSING"
```
If Git is not initialized, skip `git log` in metadata mode. Not a blocker.

### 7. Exa MCP availability

Check if `mcp__exa__web_search_exa` is available. If NOT:
- Metadata mode still works — skip Exa research, write metadata from codebase alone.
- Tell the user: "Exa MCP not configured — skipping SEO research. For better keywords, configure Exa MCP."

### 8. Mode-specific checks

**For `screenshots` mode**, also check:
```bash
echo "GEMINI_API_KEY: ${GEMINI_API_KEY:+SET}"
python3 -c "from google import genai; from PIL import Image; print('genai+pil OK')" 2>&1
python3 -c "from playwright.sync_api import sync_playwright; p = sync_playwright().start(); b = p.chromium.launch(); b.close(); p.stop(); print('playwright OK')" 2>&1

# adb + at least one device/emulator
adb devices 2>/dev/null | tail -n +2 | grep -v "^$"
```

- **No `GEMINI_API_KEY`**: ask user, or offer CSS gradient fallback.
- **No `google-genai`**: `pip3 install google-genai`
- **No `Pillow`**: `pip3 install Pillow`
- **No `playwright`**: `pip3 install playwright && python3 -m playwright install chromium`
- **No device/emulator**: guide user to start one — `android emulator list`, then `android emulator start <avd-name>`.

**For `upload` mode**, also check:
```bash
which fastlane 2>/dev/null && echo "fastlane OK" || echo "fastlane MISSING"
SERVICE_ACCOUNT_PATH=""
for p in "fastlane/service-account.json" "$HOME/.google-play/service-account.json"; do
    test -f "$p" && SERVICE_ACCOUNT_PATH="$p" && break
done
test -n "$SERVICE_ACCOUNT_PATH" && echo "GP auth OK ($SERVICE_ACCOUNT_PATH)" || echo "GP auth MISSING"

# An AAB or APK must exist to upload a release (metadata-only upload is also supported)
find . -name "*.aab" -not -path "*/build/intermediates/*" 2>/dev/null | head -3
```

**For `preview` mode**, also check:
```bash
test -f scripts/preview_googleplay.py && echo "preview script OK" || echo "preview script MISSING"
```
If missing, download it:
```bash
mkdir -p scripts
curl -fsSL "https://raw.githubusercontent.com/mikwiseman/googleplay-skill/main/scripts/preview_googleplay.py" -o scripts/preview_googleplay.py
chmod +x scripts/preview_googleplay.py
```

### Preflight summary

After all checks, show:
```
Preflight:
  Platform: [macOS|Linux] ✓
  Java: [17/21] ✓
  Android SDK: [path] ✓ | android CLI: [version or unavailable]
  Python: [version] ✓
  Project: [module path] ✓
  Git: ✓
  Exa MCP: [available/not configured]
  Gemini: [API key set/not set]
  Fastlane: [installed/not installed]
  Play auth: [path/not configured]
```

Then proceed with the requested mode.

---

## PROJECT AUTO-DETECTION

After preflight, detect project context automatically.

### App module

Find the application module (the one with `com.android.application` plugin):
```bash
find . -maxdepth 4 -name "build.gradle.kts" -o -name "build.gradle" 2>/dev/null \
  | xargs grep -l "com.android.application" 2>/dev/null \
  | grep -v build/ | head -1
```
Store as `APP_MODULE_DIR` (e.g., `./app` or `./apps/android/app`).

**Edge case — multiple app modules:** List them and ask user which to publish.

### Application ID + versionCode + versionName

Parse `$APP_MODULE_DIR/build.gradle.kts` (or `.gradle`):

```bash
APP_BUILD="$APP_MODULE_DIR/build.gradle.kts"
[ -f "$APP_BUILD" ] || APP_BUILD="$APP_MODULE_DIR/build.gradle"

# Try static parsing first
APPLICATION_ID=$(grep -E 'applicationId\s*[=(]?\s*"' "$APP_BUILD" | head -1 | sed -E 's/.*"([^"]+)".*/\1/')
VERSION_CODE=$(grep -E 'versionCode\s*[=(]?\s*[0-9]' "$APP_BUILD" | head -1 | grep -oE '[0-9]+' | head -1)
VERSION_NAME=$(grep -E 'versionName\s*[=(]?\s*"' "$APP_BUILD" | head -1 | sed -E 's/.*"([^"]+)".*/\1/')

# If any is empty (may be computed dynamically), fall back to Gradle
if [ -z "$APPLICATION_ID" ] || [ -z "$VERSION_CODE" ]; then
    # Run from project root
    ./gradlew :${APP_MODULE_DIR#./}:properties -q 2>/dev/null \
      | grep -E "^(applicationId|versionCode|versionName):" | head -5
fi
```

**Edge case — dynamic values:** If values come from `secret()`, env vars, or computed expressions, ask the user for the applicationId and the current versionCode.

### Emulator / device

List available devices:
```bash
adb devices -l 2>/dev/null | tail -n +2 | grep -v "^$"

# Prefer Pixel-like emulators for screenshots
android emulator list 2>/dev/null
```

**Prefer** a running phone-shaped emulator at 1080x1920+ resolution. If none running, offer to start one:
```bash
android emulator start <avd-name>
# or
$ANDROID_HOME/emulator/emulator -avd <avd-name> -no-window &
```

**Edge case — no AVDs:** Guide the user:
> "No Android Virtual Devices found. Create one:
> ```
> android sdk install system-images/android-34/google_apis/arm64-v8a
> android emulator create --name Pixel_7_API_34 --package 'system-images;android-34;google_apis;arm64-v8a'
> android emulator start Pixel_7_API_34
> ```"

### App icon (hi-res, for Play listing)

```bash
# Prefer adaptive icon foreground at xxxhdpi, or fall back to mipmap launcher
find "$APP_MODULE_DIR/src/main/res" -type f \
  \( -path "*mipmap-xxxhdpi*ic_launcher*.png" -o -name "ic_launcher.webp" \) 2>/dev/null | head -1
```

Play Console requires a **512x512 PNG hi-res icon** — separate from in-app. The skill will offer to upscale the xxxhdpi launcher to 512x512 if a dedicated hi-res asset doesn't exist.

### Existing localizations

Scan `res/values-*/strings.xml`:
```bash
find "$APP_MODULE_DIR/src/main/res" -maxdepth 1 -type d -name "values-*" 2>/dev/null \
  | sed 's/.*values-//' | grep -vE '(v[0-9]+|land|night|sw[0-9]+dp|w[0-9]+dp|ldrtl|mcc)' \
  | sort -u
```

Map Android locale qualifiers to Play Console locale tags:
- `values/` → `en-US` (default)
- `values-ru/` → `ru-RU`
- `values-de/` → `de-DE`
- `values-ja/` → `ja-JP`
- `values-b+zh+Hans/` → `zh-CN`
- `values-b+zh+Hant/` → `zh-TW`

**Edge case — no localizations:** Suggest `en-US` only.

### Existing fastlane (if present)

If `fastlane/metadata/android/` exists, scan for locale subdirectories. If `fastlane/Appfile` exists, read `package_name` — overrides pbxproj/gradle.

### iOS sibling detection (for smart seeding)

Check if the iOS appstore-skill is also set up in this repo:
```bash
test -d fastlane/metadata/en-US && ls fastlane/metadata/en-US/*.txt 2>/dev/null | head -3
```
If found, note it — the metadata mode will use existing iOS descriptions as a seed to avoid duplication.

---

## ANDROID EMULATOR BEST PRACTICES

These practices ensure reliable, reproducible emulator automation.

### 1. Use adb serial, not device index

```bash
# List with serial numbers
adb devices | awk 'NR>1 && /device$/ {print $1}'
# e.g., emulator-5554

EMU_SERIAL="emulator-5554"
adb -s "$EMU_SERIAL" shell wm size    # verify resolution
adb -s "$EMU_SERIAL" install -r "$APK_PATH"
adb -s "$EMU_SERIAL" exec-out screencap -p > output.png
```

### 2. Boot once, reuse across captures

Start the emulator once at the beginning, keep it running, shut down at the end.

### 3. Use deep links / activity launches for navigation

Prefer explicit activity or URL scheme over UI tapping:
```bash
# Deep link
adb -s "$EMU_SERIAL" shell am start -W -a android.intent.action.VIEW \
    -d "myapp://tab?name=spending" "$APPLICATION_ID"

# Specific activity
adb -s "$EMU_SERIAL" shell am start -n "$APPLICATION_ID/.ui.SpendingActivity"
```

**Edge case — no deep links:** Check `AndroidManifest.xml` for `<intent-filter>` with `android:scheme`. If none, either:
1. Launch and ask user to navigate manually, then trigger capture.
2. Discover activities: `adb shell pm dump $APPLICATION_ID | grep -A 2 "Activity"`.

### 4. Deterministic waits

Check app is foregrounded before capture:
```bash
for i in $(seq 1 10); do
    adb -s "$EMU_SERIAL" shell "dumpsys activity activities | grep mResumedActivity | grep -q $APPLICATION_ID" && break
    sleep 0.5
done
sleep 2  # let UI settle
```

### 5. Set appearance before launch

```bash
# Dark theme
adb -s "$EMU_SERIAL" shell "cmd uimode night yes"
# Light theme
adb -s "$EMU_SERIAL" shell "cmd uimode night no"

# Locale — requires custom setup, usually done via DevicePolicyManager or BOOT_COMPLETED intent
# For screenshots, simpler: set device locale through Settings then relaunch app
adb -s "$EMU_SERIAL" shell "setprop persist.sys.locale ru-RU; stop; start"
```

### 6. Clean state between locale switches

```bash
adb -s "$EMU_SERIAL" shell am force-stop "$APPLICATION_ID"
adb -s "$EMU_SERIAL" shell "setprop persist.sys.locale $LOCALE"
# Relaunch
adb -s "$EMU_SERIAL" shell am start -n "$APPLICATION_ID/.MainActivity"
```

### 7. Verify screenshots immediately

```bash
FILE_SIZE=$(stat -f%z "$OUT_PATH" 2>/dev/null || stat -c%s "$OUT_PATH")
# Dimensions
python3 -c "from PIL import Image; im=Image.open('$OUT_PATH'); print(im.size)"
```
If file < 10KB, retry with longer wait.

### 8. Handle emulator boot failure

```bash
adb -s "$EMU_SERIAL" shell getprop sys.boot_completed 2>/dev/null
```
If empty or `0`, emulator is still booting. Wait and retry (up to 60s).

### 9. Multi-resolution captures

For phone + 7" tablet + 10" tablet, either:
- Run multiple AVDs (cleanest) — requires creating each, launching sequentially
- Scale a single phone capture via PIL (fast, less authentic)

The skill does phone + 7" tab by default. Skips 10" unless user asks — Play Console doesn't require tablet screenshots.

---

## GATHER USER INPUT

Ask conversationally, one topic at a time.

### Locales

> "I found these languages in your `res/values-*/`: [list mapped to Play locales]. I'll create Play Console listings for: **en-US**, **ru-RU**, **de-DE**. Adjust?"

No localizations found:
> "I didn't find any localizations. I'll set up **en-US** only. Any other languages?"

### Play Console contact / developer info

Google Play doesn't require a per-app review contact (unlike Apple). But the Developer Account has a contact email + phone — those are set once at account level, not here.

What we do need per-app:
- **App category** (e.g., Finance, Productivity) — ask user
- **Content rating** — generated from IARC questionnaire (ask only if not already set)
- **Target audience** age range — ask user
- **Data safety form** answers — ask user (see Data Safety section below)

### Gemini API key (if screenshots mode and key not set)

> "For AI-generated screenshot backgrounds, I need a Gemini API key. Do you have one?"
>
> If **yes**: "Paste it here, or set `export GEMINI_API_KEY=your-key` in your shell."
>
> If **no**: "Get one free at https://aistudio.google.com/apikey (30 seconds). Or I can skip AI backgrounds and use CSS gradients instead."

Only ask what's needed for the current mode.

---

## MODE: setup

Create the full `fastlane/metadata/android/` structure. **Idempotent** — create missing files, never overwrite existing.

### Step 1: Create directory structure

For each locale:
```
fastlane/
  metadata/
    android/
      {locale}/                 # en-US, ru-RU, de-DE
        changelogs/             # per-versionCode release notes
        images/
          icon/default/         # 512x512 hi-res icon
          featureGraphic/default/
          phoneScreenshots/default/
          sevenInchScreenshots/default/
          tenInchScreenshots/default/
  Appfile
  Fastfile
  supply_config.json
```

```bash
mkdir -p fastlane/metadata/android
for LOCALE in en-US ru-RU de-DE; do
    mkdir -p "fastlane/metadata/android/$LOCALE/changelogs"
    for IMG_KIND in icon featureGraphic phoneScreenshots sevenInchScreenshots tenInchScreenshots; do
        mkdir -p "fastlane/metadata/android/$LOCALE/images/$IMG_KIND/default"
    done
done
```

### Step 2: Write Appfile

```bash
test -f fastlane/Appfile || cat > fastlane/Appfile <<EOF
json_key_file("$SERVICE_ACCOUNT_PATH")  # Or let supply auto-discover from ~/.google-play/
package_name("$APPLICATION_ID")
EOF
```

If service account path isn't known yet, write without `json_key_file` — supply will read `$SUPPLY_JSON_KEY` or `~/.google-play/service-account.json` at upload time.

### Step 3: Write Fastfile

```ruby
default_platform(:android)

platform :android do
  desc "Upload metadata only (no AAB/APK) to Google Play"
  lane :upload_metadata do
    supply(
      track: ENV["GP_TRACK"] || "internal",
      skip_upload_apk: true,
      skip_upload_aab: true,
      skip_upload_changelogs: false,
      skip_upload_metadata: false,
      skip_upload_images: false,
      skip_upload_screenshots: false,
      validate_only: false
    )
  end

  desc "Upload a new AAB + metadata to a specified track"
  lane :release do |options|
    track = options[:track] || ENV["GP_TRACK"] || "internal"
    aab_path = options[:aab] || Dir.glob("**/*.aab").reject { |p| p.include?("intermediates/") }.first
    UI.user_error!("No AAB found") unless aab_path && File.exist?(aab_path)

    supply(
      aab: aab_path,
      track: track,
      release_status: options[:release_status] || "completed",
      rollout: options[:rollout],
      skip_upload_metadata: false,
      skip_upload_changelogs: false,
      skip_upload_images: false,
      skip_upload_screenshots: false,
      validate_only: false
    )
  end

  desc "Validate everything without uploading"
  lane :validate do
    supply(
      validate_only: true,
      skip_upload_apk: true,
      skip_upload_aab: true
    )
  end
end
```

### Step 4: Write empty metadata stubs

For each locale, create empty files if not present:
- `title.txt` (30 chars)
- `short_description.txt` (80 chars)
- `full_description.txt` (4000 chars)
- `video.txt` (optional YouTube URL)

### Step 5: Write supply_config.json (skill-local, not supply's format)

```json
{
  "default_track": "internal",
  "default_release_status": "draft",
  "rollout_fraction": null,
  "notes": "Edit these to change the default target track for /googleplay upload."
}
```

### Step 6: Add secrets to .gitignore

```bash
grep -q 'service-account.json' .gitignore 2>/dev/null || cat >> .gitignore <<EOF

# Google Play service account key (secret)
fastlane/service-account.json
**/service-account.json
EOF
```

### Step 7: Confirm

List all created files. Tell the user setup is complete.

---

## MODE: metadata

Generate or refresh ALL Play metadata files by analyzing the codebase and (optionally) researching via Exa.

### Prerequisite check

Verify `fastlane/metadata/android/` exists with at least one locale. If not: "Run `/googleplay setup` first."

### Step 1: Read the codebase

1. **Features & UI**: Read Compose `@Composable` screens or XML layouts. Identify main user journeys.
2. **Localizations**: Read `res/values*/strings.xml` — understand user-facing strings.
3. **Manifest**: Read `AndroidManifest.xml` — permissions (needed for Data Safety form), intent filters, activities.
4. **Gradle**: Read `build.gradle.kts` — dependencies hint at feature set (Firebase = analytics/messaging; Billing = IAP; Maps = location; etc.).
5. **Recent changes**: `git log --oneline -20` (skip if no Git).
6. **Existing metadata**: Read all files in `fastlane/metadata/android/` — understand current state.
7. **iOS seed (if present)**: Read `fastlane/metadata/{en-US,ja,de-DE}/description.txt` and `name.txt` — use as reference for Play descriptions.

### Step 2: Exa research (if available)

```bash
date "+%Y-%m-%d %B %Y"
```

Then:
1. **Competitors**: `mcp__exa__web_search_exa("best [app category] apps Google Play [MONTH] [YEAR]")`
2. **ASO keywords**: `mcp__exa__web_search_exa("[app category] Google Play ASO keywords [MONTH] [YEAR]")`
3. **Writing patterns**: `mcp__exa__get_code_context_exa("Google Play store listing best practices full description short description")`

Use insights to write competitive keywords, descriptions, and titles.

**Exa errors:** log and continue without that data — never block on Exa.

### Step 3: Write metadata files

Enforced character limits:

**Per-locale files** (`fastlane/metadata/android/{locale}/`):

| File | Limit | Notes |
|------|-------|-------|
| `title.txt` | 30 chars | App name as shown in Play |
| `short_description.txt` | 80 chars | Tagline shown above the fold |
| `full_description.txt` | 4000 chars | Full marketing description (can include light markdown-ish formatting, but NOT `**bold**` or HTML — Play strips it) |
| `video.txt` | 1 URL | YouTube URL, optional |

**Changelogs** (`fastlane/metadata/android/{locale}/changelogs/{versionCode}.txt`):

| File | Limit | Notes |
|------|-------|-------|
| `{versionCode}.txt` | 500 chars | "What's new" for this version |

Write the current changelog file named after the detected `VERSION_CODE`.

### Writing Guidelines

- **Write idiomatic text for each locale** — NOT machine-translated English.
- **Character limits are hard limits** — count carefully.
- **No HTML, no Markdown bold/italic** in `full_description.txt` — Play strips most formatting. Use plain text with line breaks and emoji bullet points if desired.
- **No promotional claims** about rankings or prizes unless verifiable.
- **No "free" in title** — Play bans this.
- **Smart seed**: If iOS `fastlane/metadata/{locale}/description.txt` exists, use it as a reference. Truncate/expand to fit Play's `full_description.txt` (4000). Generate `short_description.txt` (80) as a distilled one-liner from iOS `subtitle.txt` (30) or promotional_text.

### Step 4: Show summary

List all generated metadata with character counts. Highlight fields close to or over limits. Ask for approval.

---

## MODE: screenshots

Run the full screenshot pipeline: capture from emulator, generate AI backgrounds, compose HTML, export final PNGs.

**Target sizes:**
- **Phone**: 1080x1920 (9:16) — or native emulator resolution if larger
- **7" tablet**: 1200x1920 (or similar 16:10 / 16:9)
- **10" tablet**: (skip unless requested)

Play Console accepts 320–3840px per side; 16:9 or 9:16. Must be at least 2 phone screenshots, max 8 per device type.

### Step 1: Prerequisites

Follow mode-specific preflight. Specifically verify:
1. **At least one emulator running** (or device) — `adb devices` returns something.
2. **GEMINI_API_KEY** — or offer CSS gradient fallback.
3. **Python deps** — `google-genai`, `Pillow`, `playwright` + Chromium.

**Solid background alternative (no Gemini):**
Dark CSS gradients per screen:
```css
background: linear-gradient(160deg, #0a2e2e 0%, #051a1a 50%, #000000 100%); /* teal */
background: linear-gradient(160deg, #2e1a0a 0%, #1a0f05 50%, #000000 100%); /* amber */
background: linear-gradient(160deg, #1a0a2e 0%, #0f051a 50%, #000000 100%); /* purple */
```

### Step 2: Analyze app screens

Read Compose `@Composable` screens or XML activities to identify **3-5 main screens**.

Look for:
- `NavHost` / `composable("route") {}` — routes in Compose nav
- `@Composable` functions with top-level `Scaffold` / `Column` — likely screens
- Tab screens (`TabRow`, `NavigationBar`, `BottomNavigation`)
- Main activities declared in `AndroidManifest.xml`

For each screen:
- Short identifier (`01_home`, `02_details`)
- Navigation: deep link (preferred), or activity intent, or ask user if UI-only
- Marketing title + subtitle per locale

Ask user to confirm list and copy.

### Step 3: Capture raw screenshots from emulator

```bash
# 1. Resolve serial
EMU_SERIAL=$(adb devices | awk 'NR>1 && /device$/ {print $1; exit}')
[ -z "$EMU_SERIAL" ] && { echo "No device"; exit 1; }

# 2. Build AAB/APK (use app module path)
./gradlew :${APP_MODULE}:assembleDebug -q 2>&1 | tail -5

APK_PATH=$(find ${APP_MODULE_DIR}/build/outputs/apk/debug -name "*.apk" | head -1)
[ -z "$APK_PATH" ] && { echo "No APK built"; exit 1; }

# 3. Install
adb -s "$EMU_SERIAL" install -r "$APK_PATH"

# 4. Set dark mode
adb -s "$EMU_SERIAL" shell "cmd uimode night yes"

# 5. For each locale + screen:
for LOCALE in en-US ru-RU de-DE; do
    # Map to Android locale format
    ANDROID_LOCALE=$(echo "$LOCALE" | sed 's/-/_/g; s/en_US/en/; s/de_DE/de/; s/ru_RU/ru/')

    # Set device locale (simplified — full approach needs a custom locale-setter APK for API 24+)
    adb -s "$EMU_SERIAL" shell "setprop persist.sys.locale $LOCALE; stop; start"
    sleep 3

    for SCREEN in 01_home 02_details 03_stats; do
        adb -s "$EMU_SERIAL" shell am force-stop "$APPLICATION_ID"

        # Navigate (deep link, or launch main activity)
        adb -s "$EMU_SERIAL" shell am start -n "$APPLICATION_ID/.MainActivity"

        # Wait for resumed activity
        for i in $(seq 1 10); do
            adb -s "$EMU_SERIAL" shell "dumpsys activity activities | grep mResumedActivity | grep -q $APPLICATION_ID" && break
            sleep 0.5
        done
        sleep 2

        # Capture
        OUT="fastlane/metadata/android/$LOCALE/images/phoneScreenshots/default/raw_${SCREEN}.png"
        mkdir -p "$(dirname "$OUT")"
        adb -s "$EMU_SERIAL" exec-out screencap -p > "$OUT"

        # Verify
        FILE_SIZE=$(stat -f%z "$OUT" 2>/dev/null || stat -c%s "$OUT")
        if [ "$FILE_SIZE" -lt 10000 ]; then
            echo "Retry: $OUT ($FILE_SIZE bytes)"
            sleep 3
            adb -s "$EMU_SERIAL" exec-out screencap -p > "$OUT"
        fi
        python3 -c "from PIL import Image; im=Image.open('$OUT'); print('$OUT', im.size)"
    done
done
```

**Edge case — build fails:** show last 20 lines, ask user to fix, don't proceed.

**Edge case — no `MainActivity`:** Parse `AndroidManifest.xml` for `<intent-filter>` with `MAIN` + `LAUNCHER`, use that activity name.

### Step 4: Generate AI backgrounds with Gemini Nano Banana 2

(Same as appstore-skill — see that file. Uses `gemini-3.1-flash-image-preview`, saves to `build/backgrounds/`.)

Color themes (example):
```python
color_themes = {
    "01_home":    "deep teal and dark cyan",
    "02_details": "warm amber and dark bronze",
    "03_stats":   "muted purple and dark violet",
}
```

Target size for phone: 1080x1920.

### Step 5: Compose HTML pages

For each locale and screen, generate HTML at 1x scale (360x640 CSS pixels → 1080x1920 at 3x):
- Full-bleed AI background (or CSS gradient fallback)
- Marketing title + subtitle top (white, subtle shadow)
- Device frame with raw screenshot, rounded corners, ~68% of page height
- All images embedded as base64 data URIs

Save to `build/compositions/{locale}/{screen}.html`.

### Step 6: Export final PNGs with Playwright

```python
from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    browser = p.chromium.launch()
    context = browser.new_context(
        viewport={"width": 360, "height": 640},
        device_scale_factor=3,
    )
    page = context.new_page()
    page.goto(f"file://{html_path}", wait_until="networkidle")
    page.wait_for_timeout(500)
    page.screenshot(path=output_path, full_page=False)
```

Save to `fastlane/metadata/android/{locale}/images/phoneScreenshots/default/{N}_framed.png` — named `1.png`, `2.png`, etc. (Play Console orders alphabetically).

### Step 7: Feature graphic

Required by Play Console. 1024x500 PNG or JPG.

Generate via Gemini:
```python
response = client.models.generate_content(
    model="gemini-3.1-flash-image-preview",
    contents=(
        f"Create a 1024x500 banner image for a Google Play app listing. "
        f"Dark background with {PRIMARY_THEME} tones. "
        f"App name '{APP_NAME}' rendered in large bold white typography, centered. "
        f"Subtle geometric accents. Clean, modern, marketing-friendly."
    ),
    config=types.GenerateContentConfig(response_modalities=["IMAGE"]),
)
```

Save to `fastlane/metadata/android/{locale}/images/featureGraphic/default/featureGraphic.png`.

Fallback (no Gemini): HTML+Playwright gradient with large title overlay.

### Step 8: Hi-res icon

Required by Play Console. 512x512 PNG with alpha.

```bash
# Find the launcher icon at the highest density
SRC=$(find "$APP_MODULE_DIR/src/main/res" -path "*mipmap-xxxhdpi*ic_launcher.png" | head -1)
[ -z "$SRC" ] && SRC=$(find "$APP_MODULE_DIR/src/main/res" -name "ic_launcher*.png" | head -1)

# Upscale to 512x512 via PIL
python3 -c "
from PIL import Image
im = Image.open('$SRC').convert('RGBA')
im = im.resize((512, 512), Image.LANCZOS)
im.save('fastlane/metadata/android/en-US/images/icon/default/icon.png')
"
```

### Step 9: Verify

Validate dimensions, file sizes, counts:
```bash
for f in fastlane/metadata/android/*/images/phoneScreenshots/default/*_framed.png; do
    python3 -c "
from PIL import Image
im = Image.open('$f')
w, h = im.size
ok = (320 <= w <= 3840 and 320 <= h <= 3840 and (w/h == 9/16 or h/w == 9/16 or abs(w/h - 9/16) < 0.01 or abs(h/w - 9/16) < 0.01))
print(f'$f', im.size, 'OK' if ok else 'OUT OF RANGE')
"
done
```

---

## MODE: preview

Generate the HTML preview dashboard.

### Prerequisite check

```bash
test -f scripts/preview_googleplay.py || {
    mkdir -p scripts
    curl -fsSL "https://raw.githubusercontent.com/mikwiseman/googleplay-skill/main/scripts/preview_googleplay.py" -o scripts/preview_googleplay.py
    chmod +x scripts/preview_googleplay.py
}
test -d fastlane/metadata/android || { echo "No metadata. Run /googleplay setup and /googleplay metadata first."; exit 1; }
```

### Generate preview

```bash
python3 scripts/preview_googleplay.py
```

Produces `build/googleplay_preview.html` — a self-contained dark-themed dashboard with:
- Locale tabs (pure CSS, no JS)
- Metadata fields with character count validation
- Screenshot gallery (phone + tablet tabs)
- Feature graphic preview
- Hi-res icon preview
- Changelog list by versionCode
- Warning banner for missing required assets

Auto-opens in browser. Use `--no-open` to skip.

---

## MODE: upload

Upload everything to Google Play Console via `fastlane supply`.

### Step 1: Check fastlane

```bash
which fastlane 2>/dev/null && fastlane --version 2>/dev/null | head -1
```

If missing, ask user to install:
> 1. `brew install fastlane`
> 2. `gem install fastlane`

### Step 2: Check fastlane config

```bash
test -f fastlane/Appfile && test -f fastlane/Fastfile && echo OK || echo MISSING
```

If missing, run setup mode's Appfile + Fastfile steps.

### Step 3: Check Play Console service account auth (MANDATORY)

**CRITICAL: Do NOT run `fastlane android` lanes without confirmed auth.**

```bash
SERVICE_ACCOUNT_PATH=""
for p in "fastlane/service-account.json" "$HOME/.google-play/service-account.json"; do
    test -f "$p" && SERVICE_ACCOUNT_PATH="$p" && break
done
```

If no service account JSON is found, walk through setup:

#### Interactive service account setup

> "Before we can upload, we need to set up a Play Console service account. One-time setup — I'll walk you through it.
>
> 1. Open [Play Console → Setup → API access](https://play.google.com/console/developers/api-access).
> 2. Link a Google Cloud project (create one if needed).
> 3. Click **"Create new service account"** — this opens Google Cloud Console.
> 4. In GCP: name the service account (e.g., `fastlane-upload`), create it, then under that service account: **Keys → Add key → Create new key → JSON → Create**. Download the `.json` file.
> 5. Back in Play Console → API access, find your service account, click **"Grant access"**, and give it at minimum:
>    - **View app information** (all permissions)
>    - **Manage production releases**
>    - **Manage testing track releases**
>    - **Edit store listing, pricing & distribution**
> 6. Tell me the path to the JSON file you downloaded.

Ask for the path, validate:
```bash
test -f "$USER_PATH" && python3 -c "import json; d=json.load(open('$USER_PATH')); print('client_email:', d.get('client_email'))" 2>&1
```

If valid, save:

```bash
# Preferred: per-user (works across all projects)
mkdir -p "$HOME/.google-play"
cp "$USER_PATH" "$HOME/.google-play/service-account.json"
chmod 600 "$HOME/.google-play/service-account.json"

# Update Appfile to reference it
sed -i.bak "s|json_key_file(.*)|json_key_file(\"$HOME/.google-play/service-account.json\")|" fastlane/Appfile 2>/dev/null || true
rm -f fastlane/Appfile.bak

# Ensure .gitignore covers per-project path if one is used instead
grep -q 'service-account.json' .gitignore 2>/dev/null || echo -e '\nfastlane/service-account.json\n**/service-account.json' >> .gitignore
```

Tell user: "Service account saved to `~/.google-play/service-account.json` (chmod 600). Added to .gitignore."

#### Verify auth works

```bash
fastlane run validate_play_store_json_key json_key:"$HOME/.google-play/service-account.json" 2>&1 | tail -5
```

If fails:
- `invalid_grant` → clock skew or revoked key — check key in GCP
- `403 permissions` → service account not granted access in Play Console — revisit step 5
- `404` → `package_name` in Appfile doesn't match any app in this Play Console account

### Step 4: Pick track + release mode

Ask user:
> "Which track to upload to?
> 1. **internal** (internal testing — up to 100 testers, instant)
> 2. **alpha** (closed testing)
> 3. **beta** (open or closed testing)
> 4. **production** (live rollout)
>
> And release status?
> - **draft** (upload files but don't publish yet — you finalize in Play Console)
> - **completed** (publish immediately, subject to review)
> - **inProgress** (rollout at fraction, 0-1)
> - **halted** (pause a rollout)"

For production, confirm: "Production is live. Rollout fraction? (e.g., 0.1 for 10%, or 1.0 for full)"

### Step 5: Upload (only after Step 3 confirmed)

**CRITICAL: Only run if Step 3 confirmed auth exists.**

```bash
# Metadata + screenshots + changelogs only (no AAB)
GP_TRACK=internal fastlane android upload_metadata

# Or: full release (AAB + everything)
fastlane android release track:internal release_status:draft
fastlane android release track:production release_status:inProgress rollout:0.1
```

### Step 6: Verify

- **"Successfully finished"** → "Upload complete. Open the Play Console to review and submit."
- **Validation errors** (character counts, missing assets, invalid AAB signing) → show the specific error, fix, retry.
- **"App not found"** → `package_name` mismatch — ask user to verify `applicationId` matches an app already created in Play Console.
- **Network / 5xx** → offer retry.

---

## MODE: bump

Increment `versionCode` (always +1) and `versionName` (ask: patch/minor/major).

### Step 1: Detect current values

```bash
APP_BUILD="$APP_MODULE_DIR/build.gradle.kts"
[ -f "$APP_BUILD" ] || APP_BUILD="$APP_MODULE_DIR/build.gradle"

CURRENT_CODE=$(grep -E 'versionCode\s*[=(]?\s*[0-9]' "$APP_BUILD" | head -1 | grep -oE '[0-9]+' | head -1)
CURRENT_NAME=$(grep -E 'versionName\s*[=(]?\s*"' "$APP_BUILD" | head -1 | sed -E 's/.*"([^"]+)".*/\1/')
```

### Step 2: Compute new values

- New `versionCode` = `CURRENT_CODE + 1`
- Ask user: "Current version is `$CURRENT_NAME` ($CURRENT_CODE). Bump as **patch** (x.y.**z**+1), **minor** (x.**y**+1.0), or **major** (**x**+1.0.0)?"

### Step 3: Update build.gradle(.kts)

```bash
# Kotlin DSL (build.gradle.kts)
sed -i.bak -E "s/(versionCode\s*=\s*)$CURRENT_CODE/\1$NEW_CODE/" "$APP_BUILD"
sed -i.bak -E "s/(versionName\s*=\s*)\"$CURRENT_NAME\"/\1\"$NEW_NAME\"/" "$APP_BUILD"
rm -f "$APP_BUILD.bak"

# Groovy DSL (build.gradle) — slightly different syntax (no `=` with parens etc.)
# Use a more permissive regex that handles both.
```

### Step 4: Create stub changelog

```bash
for LOCALE_DIR in fastlane/metadata/android/*/; do
    LOCALE=$(basename "$LOCALE_DIR")
    CHANGELOG_DIR="$LOCALE_DIR/changelogs"
    mkdir -p "$CHANGELOG_DIR"
    test -f "$CHANGELOG_DIR/$NEW_CODE.txt" || touch "$CHANGELOG_DIR/$NEW_CODE.txt"
done
```

Tell user: "Bumped to `$NEW_NAME` (versionCode $NEW_CODE). Stub changelogs created at `fastlane/metadata/android/*/changelogs/$NEW_CODE.txt` — run `/googleplay metadata` to fill them with summary from recent commits."

### Step 5: Pax Historia alignment (if applicable)

If `project.yml` (xcodegen) also exists in repo root — this is a dual-native project. Ask:
> "I see `project.yml` too — this is a dual-native (iOS + Android) project. Want me to also bump the iOS `CURRENT_PROJECT_VERSION` to match? (Recommended to keep them aligned.)"

If yes:
```bash
sed -i.bak -E "s/(CURRENT_PROJECT_VERSION:\s*)[0-9]+/\1$NEW_CODE/" project.yml
rm -f project.yml.bak
command -v xcodegen >/dev/null && xcodegen generate 2>&1 | tail -3
```

---

## MODE: full

Run the complete pipeline in order.

### 1. Preflight
Run all checks. Show status summary.

### 2. Setup
If `fastlane/metadata/android/` doesn't exist, run **setup**. Ask locales.

### 3. Metadata
Run **metadata** mode. Read codebase, Exa research, smart-seed from iOS if present, generate files. Show summary, ask for approval.

### 4. Screenshots
Run full **screenshots** pipeline. Allow skip.

### 5. Preview
Run **preview** mode. Opens browser.

**PAUSE HERE:**
> "The Google Play preview is open. Review it.
> When satisfied, say **'upload'** and pick a track (internal/alpha/beta/production).
> Or tell me what to change."

### 6. Upload
After user confirms, run **upload**. Walks through service account setup interactively if not configured.

### 7. Summary

```
Google Play Pipeline Complete!

Preflight: [macOS|Linux] ✓ | Java ✓ | Android SDK ✓ | Python ✓ | Exa [available/skipped] | Gemini [used/CSS fallback]
Setup: [created/already existed]
Metadata: [updated N locales / unchanged / seeded from iOS]
Screenshots: [N screens x M locales / skipped]
Feature graphic: [generated / existed]
Hi-res icon: [generated / existed]
Preview: build/googleplay_preview.html
Upload: [track=... status=... / skipped]
```

---

## EXECUTION

Execute the requested mode. After each step, verify output before proceeding.

On any failure:
1. Show the full error message
2. Diagnose root cause
3. Explain in plain language and offer next action
4. Ask if user wants to retry or skip

**Write permission errors:** `ls -la [parent-dir]` — check ownership.

**Play Console policy errors during review:** These are out of scope for this skill. Common ones:
- Missing privacy policy URL
- Data Safety form not completed
- Target audience not declared
- Content rating IARC not filed

If these appear, the skill can write the metadata fields but the user must complete IARC / Data Safety / policy declarations interactively in Play Console — walk them to the right page, don't try to automate.
