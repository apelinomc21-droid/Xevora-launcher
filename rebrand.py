#!/usr/bin/env python3
"""Ubah salinan Cryogenic Launcher menjadi Xevora Launcher (modifikasi tidak resmi, GPL-3.0).
Pakai: python3 rebrand.py <folder-source> <icon.png>
"""
import re, shutil, subprocess, sys
from pathlib import Path
from PIL import Image

src, icon_path = Path(sys.argv[1]), Path(sys.argv[2])
app = src / "CryogenicLauncher"
main = app / "src/main"
code = main / "java/com/russoviller/cryogenic"
res = main / "res"
REPO = "apelinomc21-droid/Xevora-launcher"


def sub(path, old, new, regex=False):
    text = path.read_text(encoding="utf-8")
    out, n = re.subn(old if regex else re.escape(old), lambda m: new, text)
    if n == 0:
        sys.exit(f"GAGAL: '{old}' tidak ditemukan di {path}")
    path.write_text(out, encoding="utf-8")


# 1. Nama, versi, ID aplikasi
props = app / "gradle.properties"
for key, value in {
    "launcher_name": "XevoraLauncher",
    "launcher_app_name": "Xevora Launcher",
    "launcher_short_name": "XVR",
    "url_home": f"https://github.com/{REPO}",
    "launcher_version_code": "3090400",
    "launcher_version_name": "3.9.4",
}.items():
    sub(props, rf"(?m)^{key}=.*$", f"{key}={value}", regex=True)
sub(app / "build.gradle.kts", 'val cryogenicApplicationId = "com.russoviller.cryogenic"',
    'val cryogenicApplicationId = "com.xevora.launcher"')

# 2. Teks di layar. Kredit pembuat asli tetap ada (wajib oleh lisensi).
KEEP = ("cryo_license_owner", "about_cryogenic_author")
NOTICE = ("Xevora Launcher: unofficial modified version of Zalith Launcher 2, "
          "based on Cryogenic Launcher by RussoViller.")
for xml in res.glob("values*/strings.xml"):
    lines = xml.read_text(encoding="utf-8").split("\n")
    for i, line in enumerate(lines):
        if 'name="cryo_unofficial_build"' in line:
            lines[i] = f'    <string name="cryo_unofficial_build">{NOTICE}</string>'
        elif not any(k in line for k in KEEP):
            lines[i] = line.replace("Cryogenic Launcher", "Xevora Launcher")
    xml.write_text("\n".join(lines), encoding="utf-8")

# 3. Cek pembaruan mengarah ke repo Xevora
upd = code / "viewmodel/LauncherUpgradeViewModel.kt"
sub(upd, "https://github.com/RussoViller/Cryogenic-Launcher/releases", f"https://github.com/{REPO}/releases")
sub(upd, '"RussoViller/Cryogenic-Launcher"', f'"{REPO}"')

# 4. Preset Super Smooth dan Super Performance (dua tombol terpisah)
renderer = code / "ui/screens/content/settings/RendererSettingsScreen.kt"
marker = """                    SwitchSettingsCard(
                        modifier = Modifier.fillMaxWidth(),
                        position = CardPosition.Top,
                        unit = AllSettings.sustainedPerformance,"""
presets = """                    SettingsCard(
                        modifier = Modifier.fillMaxWidth(),
                        position = CardPosition.Top,
                        title = "Super Smooth",
                        summary = "Resolusi 70% + performa stabil. Ketuk untuk menerapkan.",
                        onClick = {
                            AllSettings.resolutionRatio.save(70)
                            AllSettings.sustainedPerformance.save(true)
                            android.widget.Toast.makeText(context, "Super Smooth aktif", android.widget.Toast.LENGTH_SHORT).show()
                        }
                    )

                    SettingsCard(
                        modifier = Modifier.fillMaxWidth(),
                        position = CardPosition.Middle,
                        title = "Super Performance",
                        summary = "Resolusi 50% + CPU maksimum (HP bisa lebih panas). Ketuk untuk menerapkan.",
                        onClick = {
                            AllSettings.resolutionRatio.save(50)
                            AllSettings.sustainedPerformance.save(false)
                            AllSettings.cpuAffinityMode.save(com.russoviller.cryogenic.game.cpu.CpuAffinityMode.MAX)
                            android.widget.Toast.makeText(context, "Super Performance aktif", android.widget.Toast.LENGTH_SHORT).show()
                        }
                    )

""" + marker.replace("CardPosition.Top", "CardPosition.Middle")
# "context" untuk Toast
anchor = "                    SettingsCardColumn(\n"
text = renderer.read_text(encoding="utf-8")
pos = text.index(marker)
col = text.rfind("SettingsCardColumn(", 0, pos)
line_start = text.rfind("\n", 0, col) + 1
text = text[:line_start] + "                val context = LocalContext.current\n" + text[line_start:]
renderer.write_text(text, encoding="utf-8")
sub(renderer, marker, presets)

# 5. Materi asli RussoViller (maskot, logo, gambar, suara) wajib diganti (RVCL 4.4)
sub(code / "ui/screens/main/MainScreen.kt",
    "CompanionTopButton(selected = inCompanionScreen, onClick = toCompanionScreen)", "Unit")
comp = main / "assets/companion"
for name in ("hyoka.glb", "sofa.glb", "sofa.webp"):
    (comp / name).unlink(missing_ok=True)
shutil.rmtree(comp / "face", ignore_errors=True)

icon = Image.open(icon_path).convert("RGBA")


def fit(path, image=None, fmt=None):
    size = Image.open(path).size
    out = (image or icon).resize(size, Image.LANCZOS)
    out.save(path, fmt or path.suffix[1:].upper().replace("JPG", "JPEG"))


nodpi = res / "drawable-nodpi"
targets = [main / "ic_launcher-playstore.png", nodpi / "ic_launcher_backdrop.png",
           nodpi / "img_cryo_brand.png", nodpi / "ic_live_avatar_default.png"]
targets += list(res.glob("mipmap-*/ic_launcher*.webp"))
for t in targets:
    fit(t)

# Ikon adaptif: gambar penuh sudah jadi latar, lapisan depan dibuat transparan
for name in ("ic_launcher_foreground.png", "ic_launcher_monochrome.png"):
    p = nodpi / name
    Image.new("RGBA", Image.open(p).size, (0, 0, 0, 0)).save(p)

# Logo animasi: 32 bingkai 64x64
sheet = Image.new("RGBA", (2048, 64))
small = icon.resize((64, 64), Image.LANCZOS)
for i in range(32):
    sheet.paste(small, (i * 64, 0))
sheet.save(nodpi / "img_cryo_logo_frames.png")

for name in ("img_cryo_card_themes.webp", "img_cryo_card_wallpapers.webp"):
    fit(nodpi / name)

for gif in (res / "raw").glob("cursor_example_*.gif"):
    icon.resize((32, 32)).save(gif, "GIF")
for ogg in (res / "raw").glob("cryo_*.ogg"):
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "anullsrc=r=44100:cl=mono",
                    "-t", "0.1", "-c:a", "libvorbis", str(ogg)], check=True)

# 6. Menu utama bergaya dashboard: sidebar, kartu main, 4 aksi, daftar instance
HOME = r'''package com.russoviller.cryogenic.ui.screens.content.home

// Ditambahkan untuk Xevora Launcher (modifikasi tidak resmi), 2026. GPL-3.0.

import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxHeight
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.Button
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.res.painterResource
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import com.russoviller.cryogenic.R
import com.russoviller.cryogenic.game.version.installed.VersionsManager

private val Panel = Color(0xF20D1430)
private val Line = Color(0x33FFFFFF)
private val Accent = Color(0xFFE3202A)
private val Soft = Color(0xFFB9C2E0)

@Composable
fun XevoraHome(actions: CryoHomeActions) {
    val current by VersionsManager.currentVersion.collectAsStateWithLifecycle()
    val versions by VersionsManager.versions.collectAsStateWithLifecycle()
    val selected = current?.takeIf { it.isValid() }

    Row(
        modifier = Modifier.fillMaxSize().padding(8.dp),
        horizontalArrangement = Arrangement.spacedBy(8.dp)
    ) {
        // Sidebar ikon
        Surface(color = Panel, shape = RoundedCornerShape(14.dp), modifier = Modifier.fillMaxHeight()) {
            Column(
                modifier = Modifier.padding(4.dp).verticalScroll(rememberScrollState()),
                horizontalAlignment = Alignment.CenterHorizontally
            ) {
                SideIcon(R.drawable.ic_checkroom, "Skin & Cape", actions.openWardrobe)
                SideIcon(R.drawable.ic_cryo_multiplayer, "Multiplayer", actions.openMultiplayer)
                SideIcon(R.drawable.ic_add, "Download game", actions.downloadGame)
                SideIcon(R.drawable.ic_build_filled, "CryoMods", actions.openCryoMods)
                SideIcon(R.drawable.ic_play_arrow_filled, "TikTok Live", actions.openTikTokLive)
                SideIcon(R.drawable.ic_archive_filled, "File", actions.openFiles)
                SideIcon(R.drawable.ic_settings_filled, "Pengaturan", actions.openLauncherSettings)
            }
        }

        Column(
            modifier = Modifier.weight(2f).fillMaxHeight(),
            verticalArrangement = Arrangement.spacedBy(8.dp)
        ) {
            Row(verticalAlignment = Alignment.CenterVertically) {
                Text("XEVORA LAUNCHER", color = Color.White, fontWeight = FontWeight.Black, fontSize = 14.sp)
                Spacer(Modifier.weight(1f))
                Text(
                    "Akun",
                    color = Color.White,
                    fontSize = 12.sp,
                    modifier = Modifier.clickable(onClick = actions.openAccounts).padding(8.dp)
                )
            }
            // Kartu utama
            Surface(
                color = Panel,
                shape = RoundedCornerShape(16.dp),
                border = BorderStroke(1.dp, Line),
                modifier = Modifier.weight(1f).fillMaxWidth()
            ) {
                Column(
                    modifier = Modifier.padding(14.dp).verticalScroll(rememberScrollState()),
                    verticalArrangement = Arrangement.spacedBy(6.dp)
                ) {
                    Text("MULAI BERMAIN", color = Accent, fontWeight = FontWeight.Bold, fontSize = 11.sp)
                    Text(
                        selected?.getVersionName() ?: "Belum Ada Instance",
                        color = Color.White, fontWeight = FontWeight.Black, fontSize = 18.sp
                    )
                    Button(
                        onClick = { if (selected == null) actions.downloadGame() else actions.launch(null) },
                        colors = ButtonDefaults.buttonColors(containerColor = Accent, contentColor = Color.White)
                    ) {
                        Text(if (selected == null) "+ BUAT INSTANCE" else "MAINKAN")
                    }
                }
            }
            // Empat kartu aksi
            Row(
                modifier = Modifier.weight(0.8f).fillMaxWidth(),
                horizontalArrangement = Arrangement.spacedBy(8.dp)
            ) {
                ActionCard("CEK UPDATE", Modifier.weight(1f), actions.openLauncherSettings)
                ActionCard("BUKA FOLDER GAME", Modifier.weight(1f), actions.openFiles)
                ActionCard("EDIT INSTANCE", Modifier.weight(1f)) {
                    if (selected == null) actions.openVersions() else actions.openVersionSettings(selected)
                }
                ActionCard("HAPUS INSTANCE", Modifier.weight(1f), actions.openVersions)
            }
        }

        // Daftar instance
        Surface(
            color = Panel,
            shape = RoundedCornerShape(16.dp),
            border = BorderStroke(1.dp, Line),
            modifier = Modifier.weight(1f).fillMaxHeight()
        ) {
            Column(modifier = Modifier.padding(10.dp)) {
                Row(verticalAlignment = Alignment.CenterVertically) {
                    Text(
                        "INSTANCE (${versions.size})",
                        color = Color.White, fontWeight = FontWeight.Bold, fontSize = 12.sp,
                        modifier = Modifier.weight(1f)
                    )
                    Text(
                        "+ TAMBAH",
                        color = Accent, fontWeight = FontWeight.Bold, fontSize = 11.sp,
                        modifier = Modifier.clickable(onClick = actions.downloadGame).padding(6.dp)
                    )
                }
                Spacer(Modifier.height(6.dp))
                if (versions.isEmpty()) {
                    Box(modifier = Modifier.fillMaxSize(), contentAlignment = Alignment.Center) {
                        Text("Belum Ada Instance", color = Soft, fontSize = 12.sp)
                    }
                } else {
                    LazyColumn(verticalArrangement = Arrangement.spacedBy(4.dp)) {
                        items(versions) { version ->
                            val active = version == selected
                            Text(
                                version.getVersionName(),
                                color = Color.White,
                                fontSize = 12.sp,
                                modifier = Modifier
                                    .fillMaxWidth()
                                    .background(if (active) Accent else Color(0x1AFFFFFF), RoundedCornerShape(8.dp))
                                    .clickable { if (version.isValid()) VersionsManager.saveVersion(version) }
                                    .padding(10.dp)
                            )
                        }
                    }
                }
            }
        }
    }
}

@Composable
private fun SideIcon(icon: Int, label: String, onClick: () -> Unit) {
    IconButton(onClick = onClick) {
        Icon(
            painter = painterResource(icon),
            contentDescription = label,
            tint = Color.White,
            modifier = Modifier.size(22.dp)
        )
    }
}

@Composable
private fun ActionCard(title: String, modifier: Modifier, onClick: () -> Unit) {
    Surface(
        onClick = onClick,
        color = Panel,
        shape = RoundedCornerShape(12.dp),
        border = BorderStroke(1.dp, Line),
        modifier = modifier.fillMaxHeight()
    ) {
        Box(modifier = Modifier.padding(8.dp), contentAlignment = Alignment.BottomStart) {
            Text(title, color = Color.White, fontWeight = FontWeight.Bold, fontSize = 11.sp)
        }
    }
}
'''
(code / "ui/screens/content/home/XevoraHome.kt").write_text(HOME, encoding="utf-8")
launcher = code / "ui/screens/content/LauncherScreen.kt"
sub(launcher, r"CryoHome\(\s*isVisible = isVisible,\s*actions = actions\s*\)", "com.russoviller.cryogenic.ui.screens.content.home.XevoraHome(actions)", regex=True)

print("Selesai: source sudah menjadi Xevora Launcher 3.9.4")
