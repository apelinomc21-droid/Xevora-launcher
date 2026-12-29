#!/usr/bin/env python3
"""Ubah source Cryogenic Launcher (GPL-3.0) menjadi Xevora Launcher 1.0.0.
Pakai: python3 -I xevora.py <folder_source>   (icon.png harus di sebelah skrip ini)"""
import re, sys, shutil, subprocess, zipfile, glob, os
from pathlib import Path
from PIL import Image, ImageDraw

KIT = Path(__file__).resolve().parent
ROOT = Path(sys.argv[1]).resolve()
APP = ROOT / "CryogenicLauncher"
MAIN = APP / "src/main"
RES = MAIN / "res"
PKG = MAIN / "java/com/russoviller/cryogenic"

def sub(path, old, new):
    t = path.read_text(encoding="utf-8")
    if old not in t:
        sys.exit(f"GAGAL: pola tidak ditemukan di {path.name}: {old[:60]}")
    path.write_text(t.replace(old, new, 1), encoding="utf-8")

# 1. Nama, versi, ID aplikasi, kunci tanda tangan
p = APP / "gradle.properties"
t = p.read_text(encoding="utf-8")
for k, v in {"launcher_name": "XevoraLauncher", "launcher_app_name": "Xevora Launcher",
             "launcher_short_name": "XEVORA", "launcher_version_name": "1.0.0",
             "launcher_version_code": "100"}.items():
    t = re.sub(rf"(?m)^{k}=.*$", f"{k}={v}", t)
p.write_text(t, encoding="utf-8")
b = APP / "build.gradle.kts"
sub(b, 'val cryogenicApplicationId = "com.russoviller.cryogenic"', 'val cryogenicApplicationId = "com.xevora.launcher"')
# kunci uji publik (bawaan repo) supaya APK release bisa dipasang
sub(b, 'if (hasCryogenicKeystore) signingConfig = signingConfigs.getByName("cryogenic")\n            proguardFiles',
       'signingConfig = signingConfigs.getByName("debug")\n            proguardFiles')
shutil.copy(ROOT / ".github/ci/debug.keystore", Path.home() / ".android/debug.keystore") if (Path.home() / ".android").is_dir() else None

# 2. Teks: ganti nama, tetapi kredit/lisensi pembuat asli WAJIB tetap ada
for f in RES.glob("values*/*.xml"):
    out = []
    for line in f.read_text(encoding="utf-8").split("\n"):
        if not re.search(r'name="cryo_(license|unofficial)', line):
            line = line.replace("Cryogenic Launcher", "Xevora Launcher")
        if 'name="cryo_license_owner"' in line:
            line = line.replace("</string>", " Xevora Launcher is a modified version based on Cryogenic Launcher by RussoViller, and an unofficial modified version of Zalith Launcher 2.</string>")
        out.append(line)
    f.write_text("\n".join(out), encoding="utf-8")

# 3. Performa: skala 70%, core performa, mode FPS Boost / Super Smooth
s = PKG / "setting/AllSettings.kt"
sub(s, 'intSetting("resolutionRatio", 100, 25..200)', 'intSetting("resolutionRatio", 70, 25..200)')
sub(s, 'CpuAffinityMode.OFF)', 'CpuAffinityMode.PERFORMANCE)')
sub(s, 'val sustainedPerformance = boolSetting("sustainedPerformance", false)',
       'val sustainedPerformance = boolSetting("sustainedPerformance", false)\n\n    val xevoraSmooth = boolSetting("xevoraSmooth", true)')
h = PKG / "game/launch/handler/GameHandler.kt"
sub(h, '            loadLanguage(version.getVersionInfo()!!.minecraftVersion)\n            save()',
'''            loadLanguage(version.getVersionInfo()!!.minecraftVersion)

            //Xevora: FPS Boost / Super Smooth untuk HP spek rendah
            if (com.russoviller.cryogenic.setting.AllSettings.xevoraSmooth.getValue()) {
                set("renderDistance", "5")
                set("simulationDistance", "5")
                set("graphicsMode", "0")
                set("fancyGraphics", "false")
                set("particles", "2")
                set("renderClouds", "\\"false\\"")
                set("entityShadows", "false")
                set("enableVsync", "false")
                set("mipmapLevels", "0")
                set("biomeBlendRadius", "0")
            }
            save()''')
r = PKG / "ui/screens/content/settings/RendererSettingsScreen.kt"
sub(r, '''                    SwitchSettingsCard(
                        modifier = Modifier.fillMaxWidth(),
                        position = CardPosition.Top,
                        unit = AllSettings.sustainedPerformance,''',
'''                    SwitchSettingsCard(
                        modifier = Modifier.fillMaxWidth(),
                        position = CardPosition.Top,
                        unit = AllSettings.xevoraSmooth,
                        title = stringResource(R.string.xevora_smooth_title),
                        summary = stringResource(R.string.xevora_smooth_summary)
                    )

                    SwitchSettingsCard(
                        modifier = Modifier.fillMaxWidth(),
                        position = CardPosition.Middle,
                        unit = AllSettings.sustainedPerformance,''')
for d, title, desc in [("values", "FPS Boost + Super Smooth", "Low graphics for low-end phones, applied each time the game starts"),
                       ("values-in", "FPS Boost + Super Smooth", "Grafik rendah untuk HP spek rendah, diterapkan setiap game dibuka")]:
    sub(RES / d / "strings.xml", "</resources>",
        f'    <string name="xevora_smooth_title">{title}</string>\n    <string name="xevora_smooth_summary">{desc}</string>\n</resources>')

# 4. Lebih ringan + buang aset asli RussoViller (maskot): tombol dan file dihapus
m = PKG / "ui/screens/main/MainScreen.kt"
sub(m, "CompanionTopButton(selected = inCompanionScreen, onClick = toCompanionScreen)", "")
shutil.rmtree(MAIN / "assets/companion")

# 5. Ikon dan gambar merek
icon = Image.open(KIT / "icon.png").convert("RGBA")
def save(path, img):
    img.save(path, **({"lossless": True} if path.suffix == ".webp" else {}))
def resized(n): return icon.resize((n, n), Image.LANCZOS)
def circle(n):
    im = resized(n); mask = Image.new("L", (n, n), 0)
    ImageDraw.Draw(mask).ellipse((0, 0, n - 1, n - 1), fill=255); im.putalpha(mask); return im
for f in RES.glob("mipmap-*/ic_launcher*.webp"):
    n = Image.open(f).width
    save(f, circle(n) if "round" in f.name else resized(n))
save(MAIN / "ic_launcher-playstore.png", resized(512))
D = RES / "drawable-nodpi"
back = Image.new("RGBA", (576, 576), (2, 8, 70, 255))
back.alpha_composite(resized(432), (72, 72))
save(D / "ic_launcher_backdrop.png", back)
save(D / "ic_launcher_foreground.png", Image.new("RGBA", (576, 576), (0, 0, 0, 0)))
mono = Image.new("RGBA", (576, 576), (0, 0, 0, 0)); dr = ImageDraw.Draw(mono)
dr.line((195, 195, 381, 381), fill="white", width=56); dr.line((381, 195, 195, 381), fill="white", width=56)
save(D / "ic_launcher_monochrome.png", mono)
for name in ["img_cryo_brand.png", "img_hud_cryogenic.webp", "img_cryo_card_themes.webp", "img_cryo_card_wallpapers.webp"]:
    save(D / name, resized(Image.open(D / name).width))
save(D / "ic_live_avatar_default.png", circle(160))
sheet = Image.new("RGBA", (2048, 64)); 
for i in range(32): sheet.paste(resized(64), (i * 64, 0))
save(D / "img_cryo_logo_frames.png", sheet)

# 6. Suara, kursor contoh, ikon nick milik RussoViller: diganti
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "anullsrc", "-t", "0.1", "-c:a", "libvorbis", str(RES / "raw/cryo_star.ogg")], check=True)
for f in (RES / "raw").glob("cursor_example_*.gif"):
    g = Image.new("RGBA", (32, 32), (0, 0, 0, 0))
    ImageDraw.Draw(g).polygon([(2, 2), (2, 24), (9, 18), (20, 18)], fill="red", outline="white")
    g.save(f)
nick = resized(45).resize((45, 40))
save(ROOT / "CryogenicLauncher/bridge-src/res/cryogenic-nick/assets/cryogenic/textures/font/icon.png", nick)
import io
buf = io.BytesIO(); nick.save(buf, "PNG")
for jar in MAIN.glob("assets/components/**/*.jar"):
    with zipfile.ZipFile(jar) as z:
        items = [(i, z.read(i)) for i in z.infolist()]
    if any(i.filename.endswith("cryogenic/textures/font/icon.png") for i, _ in items):
        with zipfile.ZipFile(jar, "w", zipfile.ZIP_DEFLATED) as z:
            for i, data in items:
                z.writestr(i, buf.getvalue() if i.filename.endswith("cryogenic/textures/font/icon.png") else data)
print("OK: Xevora Launcher 1.0.0 siap di-build")
