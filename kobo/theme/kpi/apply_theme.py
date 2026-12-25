#!/usr/bin/env python3
"""
Applies the M&E System platform's look to KPI's sources, before the frontend is recompiled
(kobo/theme/kpi/Dockerfile). Mirrors the app's theme (frontend/src/lib/theme/theme.ts): navy
#0b2540, orange #1f7ac4 as the primary colour, Public Sans, 8px corners, the Amilen logo.

KPI keeps two theme layers, both patched here:
- the Sass palette (jsapp/scss/colors.scss), compiled into the older (MDL) screens;
- the Mantine theme (jsapp/js/theme/kobo/index.ts) for the newer components.
Every edit checks its anchor and fails the build when a KPI upgrade moved it, so a silent
partial theme can't ship.

usage: apply_theme.py <kpi source dir> <assets dir>
"""
import re
import shutil
import sys
from pathlib import Path

KPI = Path(sys.argv[1])
ASSETS = Path(sys.argv[2])

# --- the Amilen palette, in KPI's palette slots -------------------------------------------------
# neutrals with the app's navy cast (gray-800 is KPI's top bar and strong text → the app's navy)
GRAYS = {  # KPI name: (value, Mantine gray index)
    "900": ("#050f1c", 0), "800": ("#0b2540", 1), "700": ("#4a5262", 2), "600": ("#7a808c", 3),
    "500": ("#a3a9b5", 4), "400": ("#c8ccd5", 5), "300": ("#e3e6ed", 6), "200": ("#eef0f4", 7),
    "100": ("#f5f6f9", 8),
}
# KPI's primary blue scale → the app's orange
PRIMARY = {
    "dark-blue": "#165f9a", "hover-blue": "#1a6cb0", "blue": "#1f7ac4",
    "mid-blue": "#9cc9ec", "light-blue": "#d3e7f7", "bg-blue": "#eaf3fb",
}
# KPI's secondary teal (success, deployed, selection) → the app's "on track" green
SECONDARY = {
    "dark-teal": "#146536", "hover-teal": "#1a7741", "teal": "#1f8a4c",
    "mid-teal": "#8fcfa8", "light-teal": "#c7e8d3", "bg-teal": "#e5f4ea",
}
FONT = "Public Sans"


def edit(path: Path, transform):
    text = path.read_text()
    new = transform(text)
    if new == text:
        sys.exit(f"apply_theme: nothing changed in {path}; has KPI moved its theme?")
    path.write_text(new)
    print(f"  themed {path.relative_to(KPI)}")


def must(text, anchor, path):
    if anchor not in text:
        sys.exit(f"apply_theme: '{anchor[:60]}' not found in {path}; update apply_theme.py for this KPI version")


# 1. Sass palette: reassign at the end of the module, so every `colors.$kobo-…` use takes it
def sass_palette(text):
    lines = ["", "// ---- M&E System platform palette (kobo/theme/kpi/apply_theme.py) ----"]
    for name, (value, _) in GRAYS.items():
        must(text, f"$kobo-gray-{name}:", "colors.scss")
        lines.append(f"$kobo-gray-{name}: {value};")
    for name, value in {**PRIMARY, **SECONDARY}.items():
        must(text, f"$kobo-{name}:", "colors.scss")
        lines.append(f"$kobo-{name}: {value};")
    return text + "\n".join(lines) + "\n"


edit(KPI / "jsapp/scss/colors.scss", sass_palette)


# 2. Mantine theme: the gray / blue / teal scales, the font and the default radius
def mantine_theme(text):
    def scale(name, values):
        pattern = re.compile(rf"(\n    {name}: \[\n)(.*?)(\n    \],)", re.S)
        if not pattern.search(text):
            sys.exit(f"apply_theme: Mantine colour '{name}' not found; update apply_theme.py")
        body = "\n".join(f"      '{v}', // [{i}] Amilen" for i, v in enumerate(values))
        return pattern, lambda m: m.group(1) + body + m.group(3)

    grays = [v for v, _ in sorted(GRAYS.values(), key=lambda g: g[1])] + ["#ffffff"]
    blue = ["#000", "#000", "#000", "#8f3a0f", PRIMARY["dark-blue"], PRIMARY["hover-blue"], PRIMARY["blue"],
            PRIMARY["mid-blue"], PRIMARY["light-blue"], PRIMARY["bg-blue"]]
    teal = ["#000", "#000", SECONDARY["dark-teal"], SECONDARY["hover-teal"], SECONDARY["teal"],
            SECONDARY["mid-teal"], SECONDARY["light-teal"], SECONDARY["bg-teal"], "#000", "#000"]
    for name, values in (("gray", grays), ("blue", blue), ("teal", teal)):
        pattern, replace = scale(name, values)
        text = pattern.sub(replace, text, count=1)
    for anchor, value in (("fontFamily: '\"Roboto\", sans-serif'", f"fontFamily: '\"{FONT}\", \"Segoe UI\", Arial, sans-serif'"),
                          ("    md: '6px',", "    md: '8px',")):
        must(text, anchor, "theme/kobo/index.ts")
        text = text.replace(anchor, value, 1)
    return text


edit(KPI / "jsapp/js/theme/kobo/index.ts", mantine_theme)

# 3. The font everywhere KPI names Roboto (not Roboto Mono), and loaded from the app's files
for rel in ("jsapp/scss/libs/_mdl.scss", "jsapp/js/errorApp/errorTheme.ts",
            "jsapp/js/account/organization/MembersRoute.tsx"):
    path = KPI / rel
    if path.exists():
        edit(path, lambda t: re.sub(r"Roboto(?! Mono)", FONT, t))

fonts_dir = KPI / "jsapp/iita/fonts"
fonts_dir.mkdir(parents=True, exist_ok=True)
for woff in (ASSETS / "fonts").glob("*.woff2"):
    shutil.copy(woff, fonts_dir / woff.name)
(KPI / "jsapp/iita/public-sans.css").write_text("""\
/* Public Sans, the M&E platform's font (latin and latin-ext, variable weight 400-700) */
@font-face {
  font-family: "Public Sans";
  font-style: normal;
  font-weight: 400 700;
  font-display: swap;
  src: url("./fonts/public-sans-latin.woff2") format("woff2");
  unicode-range: U+0000-00FF, U+0131, U+0152-0153, U+02BB-02BC, U+02C6, U+02DA, U+02DC, U+0304, U+0308,
    U+0329, U+2000-206F, U+20AC, U+2122, U+2191, U+2193, U+2212, U+2215, U+FEFF, U+FFFD;
}
@font-face {
  font-family: "Public Sans";
  font-style: normal;
  font-weight: 400 700;
  font-display: swap;
  src: url("./fonts/public-sans-latin-ext.woff2") format("woff2");
  unicode-range: U+0100-02BA, U+02BD-02C5, U+02C7-02CC, U+02CE-02D7, U+02DD-02FF, U+1D00-1DBF, U+1E00-1E9F,
    U+1EF2-1EFF, U+2020, U+20A0-20AB, U+20AD-20C0, U+2113, U+2C60-2C7F, U+A720-A7FF;
}
""")


def fonts_ts(text):
    must(text, "import '@fontsource/roboto/400.css'", "fonts.ts")
    return "// The M&E platform's font (kobo/theme/kpi/apply_theme.py); Roboto stays as a fallback\n" \
           "import '../iita/public-sans.css'\n" + text


edit(KPI / "jsapp/js/fonts.ts", fonts_ts)

# 4. The logo in the top bar (wide and, on small screens, the mark) and the favicon
shutil.copy(ASSETS / "brand_logo.png", KPI / "jsapp/img/brand_logo.png")
shutil.copy(ASSETS / "brand_mark.png", KPI / "jsapp/img/brand_mark.png")


def navigation(text):
    for old, new in (("url('../img/kobologo_symbol.svg')", "url('../img/brand_mark.png')"),
                     ("url('../img/kobologo.svg')", "url('../img/brand_logo.png')")):
        must(text, old, "_kobo.navigation.scss")
        text = text.replace(old, new)
    return text


edit(KPI / "jsapp/scss/components/_kobo.navigation.scss", navigation)
# the platform's favicon (frontend/src/app/favicon.ico; favicon.png is its 48px image)
for favicon in (KPI / "static/favicon.png", KPI / "jsapp/img/favicon.png", KPI / "static/apple-touch-icon.png"):
    shutil.copy(ASSETS / "favicon.png", favicon)
shutil.copy(ASSETS / "favicon.ico", KPI / "static/favicon.ico")
# the app's other icons (home screen, manifest): the platform's mark instead of Kobo's
for icon in ("static/android-chrome-192x192.png", "static/android-chrome-256x256.png"):
    shutil.copy(ASSETS / "brand_mark.png", KPI / icon)

# 5. The browser tab title: "Integrated Data Collection and M&E System" instead of "KoboToolbox"
PLATFORM = "Integrated Data Collection and M&E System"


def page_title(text):
    must(text, "<title>KoboToolbox {% block title %}", "base_simple.html")
    text = text.replace("<title>KoboToolbox {% block title %}", f"<title>{PLATFORM} {{% block title %}}")
    return text.replace("KoboToolbox is a free toolkit", f"{PLATFORM}: a toolkit")


edit(KPI / "kpi/templates/base_simple.html", page_title)

# the single-page app sets its own titles (react-document-title): "<page> | KoboToolbox" and "KoboToolbox"
retitled = 0
for source in (KPI / "jsapp/js").rglob("*"):
    if source.suffix not in (".js", ".jsx", ".ts", ".tsx") or source.name.endswith((".tests.tsx", ".stories.tsx")):
        continue
    text = source.read_text()
    if "DocumentTitle" not in text:
        continue
    updated = (text.replace("| KoboToolbox", f"| {PLATFORM}").replace("title='KoboToolbox'", f"title='{PLATFORM}'"))
    if updated != text:
        source.write_text(updated)
        retitled += 1
if not retitled:
    sys.exit("apply_theme: no DocumentTitle titles found, KPI changed")
print(f"{retitled} page titles renamed")
# 6. Sign-out: the menu's Logout ends KPI's session (allauth headless DELETE) and then reloads, which
# sent the user back through Keycloak's still-open session, signing them straight in again. Hand over
# to the platform's single sign-out instead (iita_kpi/views.py single_logout).
edit(KPI / "jsapp/js/components/header/accountMenu.tsx",
     lambda text: (must(text, "window.location.replace('')", "accountMenu.tsx"),
                   text.replace("window.location.replace('')", "window.location.replace('/iita-sso/logout/')"))[1])
print("Amilen theme applied")
