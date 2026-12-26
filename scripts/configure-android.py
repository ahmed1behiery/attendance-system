import os
import xml.etree.ElementTree as ET
from PIL import Image, ImageDraw

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
RES = os.path.join(ROOT, "android", "app", "src", "main", "res")
ICON_SRC = os.path.join(ROOT, "icons", "icon-512.png")
MASKABLE_SRC = os.path.join(ROOT, "icons", "icon-maskable-512.png")

APP_NAME = "الحضور والغياب"
BG_COLOR_TOP = (33, 58, 138, 255)      # #213a8a
BG_COLOR_BOTTOM = (51, 48, 127, 255)   # #33307f
BG_HEX = "#1e3a8a"

if not os.path.isdir(RES):
    raise SystemExit(f"Android res directory not found: {RES}")

icon_img = Image.open(ICON_SRC).convert("RGBA")
maskable_img = Image.open(MASKABLE_SRC).convert("RGBA")


def make_gradient(w, h):
    canvas = Image.new("RGBA", (w, h))
    # Fast 1D gradient resized smoothly to avoid slow Python per-pixel loops on large splashes
    strip = Image.new("RGBA", (64, 64))
    px = strip.load()
    for y in range(64):
        for x in range(64):
            t = (x + y) / 126.0
            r = int(BG_COLOR_TOP[0] * (1 - t) + BG_COLOR_BOTTOM[0] * t)
            g = int(BG_COLOR_TOP[1] * (1 - t) + BG_COLOR_BOTTOM[1] * t)
            b = int(BG_COLOR_TOP[2] * (1 - t) + BG_COLOR_BOTTOM[2] * t)
            px[x, y] = (r, g, b, 255)
    return strip.resize((w, h), Image.Resampling.BILINEAR)


def make_round_icon(src, size):
    resized = src.resize((size, size), Image.Resampling.LANCZOS)
    mask = Image.new("L", (size * 2, size * 2), 0)
    draw = ImageDraw.Draw(mask)
    draw.ellipse([0, 0, size * 2 - 1, size * 2 - 1], fill=255)
    mask = mask.resize((size, size), Image.Resampling.LANCZOS)
    out = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    out.paste(resized, (0, 0), mask=mask)
    return out


# 1) Legacy & adaptive launcher icons across all Android densities
LEGACY_SIZES = {
    "mipmap-mdpi": 48,
    "mipmap-hdpi": 72,
    "mipmap-xhdpi": 96,
    "mipmap-xxhdpi": 144,
    "mipmap-xxxhdpi": 192,
}
FOREGROUND_SIZES = {
    "mipmap-mdpi": 108,
    "mipmap-hdpi": 162,
    "mipmap-xhdpi": 216,
    "mipmap-xxhdpi": 324,
    "mipmap-xxxhdpi": 432,
}

for folder, size in LEGACY_SIZES.items():
    out_dir = os.path.join(RES, folder)
    os.makedirs(out_dir, exist_ok=True)
    icon_img.resize((size, size), Image.Resampling.LANCZOS).save(
        os.path.join(out_dir, "ic_launcher.png"), "PNG"
    )
    make_round_icon(maskable_img, size).save(
        os.path.join(out_dir, "ic_launcher_round.png"), "PNG"
    )

for folder, size in FOREGROUND_SIZES.items():
    out_dir = os.path.join(RES, folder)
    os.makedirs(out_dir, exist_ok=True)
    canvas = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    # Keep graphic well inside the 66% adaptive icon safe zone
    inner_size = int(size * 0.62)
    inner = icon_img.resize((inner_size, inner_size), Image.Resampling.LANCZOS)
    offset = (size - inner_size) // 2
    canvas.alpha_composite(inner, (offset, offset))
    canvas.save(os.path.join(out_dir, "ic_launcher_foreground.png"), "PNG")

# Adaptive icon XMLs
anydpi_dir = os.path.join(RES, "mipmap-anydpi-v26")
os.makedirs(anydpi_dir, exist_ok=True)
adaptive_xml = """<?xml version="1.0" encoding="utf-8"?>
<adaptive-icon xmlns:android="http://schemas.android.com/apk/res/android">
    <background android:drawable="@drawable/ic_launcher_background"/>
    <foreground android:drawable="@mipmap/ic_launcher_foreground"/>
</adaptive-icon>
"""
for name in ("ic_launcher.xml", "ic_launcher_round.xml"):
    with open(os.path.join(anydpi_dir, name), "w", encoding="utf-8") as f:
        f.write(adaptive_xml)

drawable_dir = os.path.join(RES, "drawable")
os.makedirs(drawable_dir, exist_ok=True)
bg_xml = f"""<?xml version="1.0" encoding="utf-8"?>
<shape xmlns:android="http://schemas.android.com/apk/res/android" android:shape="rectangle">
    <gradient
        android:angle="315"
        android:startColor="#213a8a"
        android:endColor="#33307f"
        android:type="linear" />
</shape>
"""
with open(os.path.join(drawable_dir, "ic_launcher_background.xml"), "w", encoding="utf-8") as f:
    f.write(bg_xml)

# 2) Replace Capacitor default splash PNGs wherever they exist with branded gradient + icon
for dirpath, _, filenames in os.walk(RES):
    for fn in filenames:
        if fn == "splash.png":
            sp_path = os.path.join(dirpath, fn)
            try:
                with Image.open(sp_path) as existing:
                    w, h = existing.size
            except Exception:
                w, h = 480, 320
            splash = make_gradient(w, h)
            logo_size = int(min(w, h) * 0.36)
            logo = icon_img.resize((logo_size, logo_size), Image.Resampling.LANCZOS)
            splash.alpha_composite(logo, ((w - logo_size) // 2, (h - logo_size) // 2))
            splash.convert("RGB").save(sp_path, "PNG", optimize=True)

# 3) Update strings.xml with Arabic app name
strings_path = os.path.join(RES, "values", "strings.xml")
if os.path.isfile(strings_path):
    tree = ET.parse(strings_path)
    root = tree.getroot()
    for elem in root.findall("string"):
        if elem.get("name") in ("app_name", "title_activity_main"):
            elem.text = APP_NAME
    tree.write(strings_path, encoding="utf-8", xml_declaration=True)

# 4) Patch styles.xml for matching status bar color
styles_path = os.path.join(RES, "values", "styles.xml")
if os.path.isfile(styles_path):
    with open(styles_path, "r", encoding="utf-8") as f:
        styles_txt = f.read()
    target = '<style name="AppTheme.NoActionBar" parent="Theme.AppCompat.DayNight.NoActionBar">'
    if target in styles_txt and "android:statusBarColor" not in styles_txt:
        replacement = (
            target + "\n"
            f'        <item name="android:statusBarColor">{BG_HEX}</item>\n'
            '        <item name="android:windowLightStatusBar">false</item>'
        )
        styles_txt = styles_txt.replace(target, replacement, 1)
        with open(styles_path, "w", encoding="utf-8") as f:
            f.write(styles_txt)

print("Configured Android icons, splash screens, strings, and status bar successfully.")
