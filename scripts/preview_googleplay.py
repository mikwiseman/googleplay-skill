#!/usr/bin/env python3
"""Generate a self-contained HTML preview of all Google Play metadata and screenshots.

Reads fastlane/metadata/android/{locale}/ (title, short_description, full_description,
video, changelogs/*.txt, images/{icon,featureGraphic,phoneScreenshots,sevenInchScreenshots,
tenInchScreenshots}/default/) and produces build/googleplay_preview.html — a dark-themed
dashboard with locale tabs, character counts, screenshot gallery, and validation warnings.

Auto-detects locales, feature graphic, hi-res icon. Sibling to preview_appstore.py.

Usage:
    python3 scripts/preview_googleplay.py [--no-open]
"""

import base64
import html
import json
import os
import sys
import webbrowser
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
METADATA_DIR = ROOT / "fastlane" / "metadata" / "android"
OUTPUT_DIR = ROOT / "build"
OUTPUT_FILE = OUTPUT_DIR / "googleplay_preview.html"

# Play Console locale labels (BCP-47)
LOCALE_LABELS = {
    "af": "Afrikaans",
    "am": "Amharic",
    "ar": "Arabic",
    "az-AZ": "Azerbaijani",
    "be": "Belarusian",
    "bg": "Bulgarian",
    "bn-BD": "Bengali",
    "ca": "Catalan",
    "cs-CZ": "Czech",
    "da-DK": "Danish",
    "de-DE": "German",
    "el-GR": "Greek",
    "en-AU": "English (Australia)",
    "en-CA": "English (Canada)",
    "en-GB": "English (UK)",
    "en-IN": "English (India)",
    "en-SG": "English (Singapore)",
    "en-US": "English (US)",
    "en-ZA": "English (South Africa)",
    "es-419": "Spanish (Latin America)",
    "es-ES": "Spanish (Spain)",
    "es-US": "Spanish (US)",
    "et": "Estonian",
    "eu-ES": "Basque",
    "fa": "Persian",
    "fi-FI": "Finnish",
    "fil": "Filipino",
    "fr-CA": "French (Canada)",
    "fr-FR": "French (France)",
    "gl-ES": "Galician",
    "hi-IN": "Hindi",
    "hr": "Croatian",
    "hu-HU": "Hungarian",
    "hy-AM": "Armenian",
    "id": "Indonesian",
    "is-IS": "Icelandic",
    "it-IT": "Italian",
    "iw-IL": "Hebrew",
    "ja-JP": "Japanese",
    "ka-GE": "Georgian",
    "kk": "Kazakh",
    "km-KH": "Khmer",
    "kn-IN": "Kannada",
    "ko-KR": "Korean",
    "ky-KG": "Kyrgyz",
    "lo-LA": "Lao",
    "lt": "Lithuanian",
    "lv": "Latvian",
    "mk-MK": "Macedonian",
    "ml-IN": "Malayalam",
    "mn-MN": "Mongolian",
    "mr-IN": "Marathi",
    "ms": "Malay",
    "my-MM": "Burmese",
    "ne-NP": "Nepali",
    "nl-NL": "Dutch",
    "no-NO": "Norwegian",
    "pl-PL": "Polish",
    "pt-BR": "Portuguese (Brazil)",
    "pt-PT": "Portuguese (Portugal)",
    "rm": "Romansh",
    "ro": "Romanian",
    "ru-RU": "Russian",
    "si-LK": "Sinhala",
    "sk": "Slovak",
    "sl": "Slovenian",
    "sr": "Serbian",
    "sv-SE": "Swedish",
    "sw": "Swahili",
    "ta-IN": "Tamil",
    "te-IN": "Telugu",
    "th": "Thai",
    "tr-TR": "Turkish",
    "uk": "Ukrainian",
    "ur": "Urdu",
    "uz": "Uzbek",
    "vi": "Vietnamese",
    "zh-CN": "Chinese (Simplified)",
    "zh-HK": "Chinese (Hong Kong)",
    "zh-TW": "Chinese (Traditional)",
    "zu": "Zulu",
}

CHAR_LIMITS = {
    "title": 30,
    "short_description": 80,
    "full_description": 4000,
    "changelog": 500,
}

FIELD_FILES = [
    ("title", "title.txt"),
    ("short_description", "short_description.txt"),
    ("full_description", "full_description.txt"),
    ("video", "video.txt"),
]

SCREENSHOT_KINDS = [
    ("phone", "phoneScreenshots"),
    ("7\" tablet", "sevenInchScreenshots"),
    ("10\" tablet", "tenInchScreenshots"),
]


def read_text(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8").strip()
    except (FileNotFoundError, IsADirectoryError):
        return ""


def b64_data_uri(path: Path) -> str:
    mime = "image/png" if path.suffix.lower() == ".png" else "image/jpeg"
    data = base64.b64encode(path.read_bytes()).decode("ascii")
    return f"data:{mime};base64,{data}"


def detect_locales() -> list[str]:
    if not METADATA_DIR.exists():
        return []
    locales = [
        d.name for d in METADATA_DIR.iterdir()
        if d.is_dir() and not d.name.startswith(".")
    ]
    return sorted(locales)


def collect_locale(locale: str) -> dict:
    ldir = METADATA_DIR / locale
    fields = {}
    for key, fname in FIELD_FILES:
        fields[key] = read_text(ldir / fname)

    # Changelogs: sorted by versionCode descending
    changelogs_dir = ldir / "changelogs"
    changelogs = []
    if changelogs_dir.exists():
        for f in sorted(changelogs_dir.glob("*.txt"), key=lambda p: int(p.stem) if p.stem.isdigit() else 0, reverse=True):
            if f.stem.isdigit():
                changelogs.append({
                    "version_code": int(f.stem),
                    "text": read_text(f),
                })

    # Images
    images = {}
    img_root = ldir / "images"
    if img_root.exists():
        # Icon
        icon_path = img_root / "icon" / "default" / "icon.png"
        if icon_path.exists():
            images["icon"] = b64_data_uri(icon_path)

        # Feature graphic
        for ext in ("png", "jpg", "jpeg"):
            fg = img_root / "featureGraphic" / "default" / f"featureGraphic.{ext}"
            if fg.exists():
                images["featureGraphic"] = b64_data_uri(fg)
                break

        # Screenshots
        screenshots = {}
        for label, dirname in SCREENSHOT_KINDS:
            ss_dir = img_root / dirname / "default"
            if ss_dir.exists():
                pngs = sorted(ss_dir.glob("*.png"))
                # Prefer _framed.png if any exist; otherwise all pngs
                framed = [p for p in pngs if p.stem.endswith("_framed")]
                pool = framed if framed else [p for p in pngs if not p.stem.startswith("raw_")]
                if pool:
                    screenshots[label] = [b64_data_uri(p) for p in pool]
        images["screenshots"] = screenshots

    return {
        "locale": locale,
        "label": LOCALE_LABELS.get(locale, locale),
        "fields": fields,
        "changelogs": changelogs,
        "images": images,
    }


def check_field(key: str, text: str) -> tuple[str, str]:
    """Returns (status_class, status_label)."""
    if not text:
        return ("empty", "Not set")
    limit = CHAR_LIMITS.get(key)
    if limit is None:
        return ("ok", f"{len(text)} chars")
    if len(text) > limit:
        return ("over", f"{len(text)}/{limit} ← over limit")
    if len(text) > limit * 0.9:
        return ("warn", f"{len(text)}/{limit}")
    return ("ok", f"{len(text)}/{limit}")


def render_html(locales_data: list[dict]) -> str:
    # Warnings
    warnings = []
    if not locales_data:
        warnings.append("No locale directories found under fastlane/metadata/android/")
    for ld in locales_data:
        for key, _ in FIELD_FILES:
            if key == "video":
                continue  # optional
            if not ld["fields"].get(key):
                warnings.append(f"{ld['locale']}: {key}.txt missing or empty")
        if "icon" not in ld["images"]:
            warnings.append(f"{ld['locale']}: hi-res icon missing (required)")
        if "featureGraphic" not in ld["images"]:
            warnings.append(f"{ld['locale']}: feature graphic missing (required)")
        phone_ss = ld["images"].get("screenshots", {}).get("phone", [])
        if len(phone_ss) < 2:
            warnings.append(f"{ld['locale']}: need at least 2 phone screenshots (have {len(phone_ss)})")

    warn_html = ""
    if warnings:
        items = "".join(f"<li>{html.escape(w)}</li>" for w in warnings)
        warn_html = f'<div class="warn-banner"><strong>⚠ Validation:</strong><ul>{items}</ul></div>'

    # Tabs
    tabs_html = ""
    panels_html = ""
    for i, ld in enumerate(locales_data):
        checked = "checked" if i == 0 else ""
        tab_id = f"tab-{ld['locale']}"
        tabs_html += f'<input type="radio" name="locale-tab" id="{tab_id}" {checked}>'
        tabs_html += f'<label for="{tab_id}" class="tab-label">{html.escape(ld["label"])}</label>'

        # Fields
        fields_html = ""
        for key, _ in FIELD_FILES:
            text = ld["fields"].get(key, "")
            status_class, status_label = check_field(key, text)
            body = html.escape(text) if text else "<em>Not set</em>"
            if key == "full_description":
                body = f'<pre class="full-desc">{body}</pre>'
            fields_html += f"""
              <div class="field">
                <div class="field-label">
                  <span>{key}</span>
                  <span class="status {status_class}">{status_label}</span>
                </div>
                <div class="field-body">{body}</div>
              </div>
            """

        # Changelogs
        cl_html = ""
        if ld["changelogs"]:
            for cl in ld["changelogs"]:
                status_class, status_label = check_field("changelog", cl["text"])
                body = html.escape(cl["text"]) if cl["text"] else "<em>Not set</em>"
                cl_html += f"""
                  <div class="changelog">
                    <div class="changelog-head">
                      <strong>versionCode {cl['version_code']}</strong>
                      <span class="status {status_class}">{status_label}</span>
                    </div>
                    <pre>{body}</pre>
                  </div>
                """
        else:
            cl_html = '<p class="muted">No changelogs yet. Run <code>/googleplay bump</code> then <code>/googleplay metadata</code>.</p>'

        # Images
        img_html = ""
        if ld["images"].get("icon"):
            img_html += f'<div class="asset"><div class="asset-label">Hi-res icon (512×512)</div><img class="icon-preview" src="{ld["images"]["icon"]}"></div>'
        if ld["images"].get("featureGraphic"):
            img_html += f'<div class="asset"><div class="asset-label">Feature graphic (1024×500)</div><img class="feature-preview" src="{ld["images"]["featureGraphic"]}"></div>'

        # Screenshots per kind
        ss_html = ""
        for kind_label, _ in SCREENSHOT_KINDS:
            shots = ld["images"].get("screenshots", {}).get(kind_label, [])
            if shots:
                imgs = "".join(f'<img src="{s}">' for s in shots)
                ss_html += f"""
                  <div class="ss-section">
                    <h4>{kind_label} ({len(shots)})</h4>
                    <div class="ss-gallery">{imgs}</div>
                  </div>
                """
        if not ss_html:
            ss_html = '<p class="muted">No screenshots. Run <code>/googleplay screenshots</code>.</p>'

        panels_html += f"""
          <div class="panel" data-locale="{ld['locale']}">
            <section>
              <h2>Store listing</h2>
              {fields_html}
            </section>
            <section>
              <h2>What's new (changelogs)</h2>
              {cl_html}
            </section>
            <section>
              <h2>Assets</h2>
              {img_html}
            </section>
            <section>
              <h2>Screenshots</h2>
              {ss_html}
            </section>
          </div>
        """

    # Pure-CSS tabs
    panel_selectors = "\n".join(
        f"#tab-{ld['locale']}:checked ~ .panels .panel[data-locale=\"{ld['locale']}\"] {{ display: block; }}"
        for ld in locales_data
    )
    label_selectors = "\n".join(
        f"#tab-{ld['locale']}:checked ~ .tabs label[for=\"tab-{ld['locale']}\"] {{ background: var(--accent); color: #000; }}"
        for ld in locales_data
    )

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<title>Google Play Preview</title>
<style>
:root {{
  --bg: #0e0e10;
  --card: #18181b;
  --border: #2a2a30;
  --text: #e4e4e7;
  --muted: #71717a;
  --accent: #a8ff5e;
  --warn: #fbbf24;
  --err: #f87171;
  --ok: #a1a1aa;
}}
* {{ box-sizing: border-box; }}
body {{
  margin: 0;
  background: var(--bg);
  color: var(--text);
  font-family: -apple-system, system-ui, sans-serif;
  padding: 2rem;
  line-height: 1.5;
}}
h1 {{ font-size: 1.5rem; margin: 0 0 0.5rem 0; }}
h2 {{ font-size: 1.1rem; margin: 0 0 1rem 0; color: var(--accent); }}
h4 {{ margin: 0 0 0.5rem 0; color: var(--muted); font-weight: 500; }}
header {{ margin-bottom: 2rem; }}
.subtitle {{ color: var(--muted); font-size: 0.9rem; }}
.warn-banner {{
  background: #2a1e05;
  border: 1px solid #7c5a0f;
  padding: 1rem;
  border-radius: 8px;
  margin-bottom: 1.5rem;
  color: var(--warn);
}}
.warn-banner ul {{ margin: 0.5rem 0 0 1rem; padding: 0; }}
input[type=radio] {{ display: none; }}
.tabs {{ display: flex; flex-wrap: wrap; gap: 0.25rem; margin-bottom: 1.5rem; border-bottom: 1px solid var(--border); padding-bottom: 0.5rem; }}
.tab-label {{
  padding: 0.4rem 0.9rem;
  border: 1px solid var(--border);
  border-radius: 6px;
  cursor: pointer;
  font-size: 0.85rem;
  background: var(--card);
  color: var(--text);
}}
.tab-label:hover {{ border-color: var(--accent); }}
.panels {{ display: block; }}
.panel {{ display: none; }}
{panel_selectors}
{label_selectors}
section {{
  background: var(--card);
  border: 1px solid var(--border);
  border-radius: 8px;
  padding: 1.25rem;
  margin-bottom: 1rem;
}}
.field {{
  padding: 0.75rem 0;
  border-bottom: 1px solid var(--border);
}}
.field:last-child {{ border-bottom: none; }}
.field-label {{
  display: flex;
  justify-content: space-between;
  font-size: 0.85rem;
  color: var(--muted);
  margin-bottom: 0.4rem;
  font-family: ui-monospace, monospace;
}}
.field-body {{ white-space: pre-wrap; }}
.full-desc {{
  white-space: pre-wrap;
  font-family: inherit;
  margin: 0;
  max-height: 400px;
  overflow-y: auto;
  padding: 0.75rem;
  background: #111;
  border-radius: 4px;
}}
.status {{
  font-family: ui-monospace, monospace;
  font-size: 0.8rem;
}}
.status.empty {{ color: var(--err); }}
.status.warn {{ color: var(--warn); }}
.status.over {{ color: var(--err); font-weight: 700; }}
.status.ok {{ color: var(--ok); }}
.changelog {{
  border: 1px solid var(--border);
  border-radius: 6px;
  padding: 0.75rem;
  margin-bottom: 0.5rem;
}}
.changelog-head {{
  display: flex;
  justify-content: space-between;
  margin-bottom: 0.5rem;
}}
.changelog pre {{
  margin: 0;
  white-space: pre-wrap;
  font-family: inherit;
}}
.asset {{ margin-bottom: 1rem; }}
.asset-label {{
  font-size: 0.85rem;
  color: var(--muted);
  margin-bottom: 0.4rem;
}}
.icon-preview {{
  width: 128px;
  height: 128px;
  border-radius: 22px;
  display: block;
  background: #222;
}}
.feature-preview {{
  max-width: 100%;
  border-radius: 6px;
  display: block;
  border: 1px solid var(--border);
}}
.ss-section {{ margin-bottom: 1.25rem; }}
.ss-gallery {{
  display: flex;
  gap: 0.75rem;
  overflow-x: auto;
  padding-bottom: 0.5rem;
}}
.ss-gallery img {{
  height: 360px;
  border-radius: 8px;
  flex-shrink: 0;
  background: #222;
}}
.muted {{ color: var(--muted); font-size: 0.9rem; }}
code {{
  background: #222;
  padding: 0.1rem 0.35rem;
  border-radius: 3px;
  font-size: 0.85em;
}}
</style>
</head>
<body>
<header>
  <h1>Google Play Preview</h1>
  <div class="subtitle">Generated from <code>fastlane/metadata/android/</code></div>
</header>
{warn_html}
{tabs_html}
<div class="tabs">
  {''.join(f'<label for="tab-{ld["locale"]}" class="tab-label">{html.escape(ld["label"])}</label>' for ld in locales_data)}
</div>
<div class="panels">
{panels_html}
</div>
</body>
</html>
"""


def main():
    args = sys.argv[1:]
    no_open = "--no-open" in args

    locales = detect_locales()
    if not locales:
        print(f"No locales found under {METADATA_DIR}", file=sys.stderr)
        print("Run /googleplay setup first.", file=sys.stderr)
        sys.exit(1)

    data = [collect_locale(loc) for loc in locales]

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    OUTPUT_FILE.write_text(render_html(data), encoding="utf-8")
    print(f"Generated: {OUTPUT_FILE}")

    if not no_open:
        webbrowser.open(f"file://{OUTPUT_FILE.resolve()}")


if __name__ == "__main__":
    main()
