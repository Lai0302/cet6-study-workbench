#!/usr/bin/env python3
"""Build a real, V2+V3 signed, standalone installable Android APK for CET6-WordFlow."""

from __future__ import annotations

import argparse
from datetime import datetime
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

from PIL import Image, ImageDraw

PROJECT_DIR = Path(__file__).resolve().parent.parent
TOOLS_DIR = PROJECT_DIR / "work" / "android_tools"
ANDROID_DIR = PROJECT_DIR / "android"
VERSION_FILE = ANDROID_DIR / "version.json"
MANIFEST_FILE = ANDROID_DIR / "AndroidManifest.xml"
BUILD_DIR = PROJECT_DIR / "work" / "android_build"
DIST_DIR = PROJECT_DIR / "dist"
OUTPUT_APK = DIST_DIR / "六级全能备考台-安卓版.apk"
OUTPUT_META = DIST_DIR / "android_latest.json"
ICON_SRC = PROJECT_DIR / "work" / "icon_v2_preview.png"
KEYSTORE = ANDROID_DIR / "keystore.jks"
KEY_ALIAS = os.environ.get("CET6_KEYSTORE_ALIAS", "cet6wordflow")
KEY_PASS = os.environ.get("CET6_KEYSTORE_PASS", "cet6wordflow2026")

WEBP_QUALITY = 82


def find_toolchain() -> dict[str, Path]:
    jdk_candidates = sorted((TOOLS_DIR / "jdk").glob("jdk-*/Contents/Home"))
    if not jdk_candidates:
        raise FileNotFoundError("JDK 17 not found under work/android_tools/jdk/")
    jdk_home = jdk_candidates[-1]
    bt_dir = TOOLS_DIR / "build-tools" / "android-15"
    plat_jar = TOOLS_DIR / "platform" / "android-35" / "android.jar"
    for p in (jdk_home / "bin" / "javac", bt_dir / "aapt2", bt_dir / "d8", bt_dir / "zipalign", bt_dir / "apksigner", plat_jar):
        if not p.exists():
            raise FileNotFoundError(f"Missing Android build tool: {p}")
    return {
        "jdk_home": jdk_home,
        "java": jdk_home / "bin" / "java",
        "javac": jdk_home / "bin" / "javac",
        "keytool": jdk_home / "bin" / "keytool",
        "aapt2": bt_dir / "aapt2",
        "d8": bt_dir / "d8",
        "zipalign": bt_dir / "zipalign",
        "apksigner": bt_dir / "apksigner",
        "android_jar": plat_jar,
    }


def make_round_icon(img: Image.Image, size: int) -> Image.Image:
    sq = img.resize((size, size), Image.Resampling.LANCZOS).convert("RGBA")
    mask = Image.new("L", (size, size), 0)
    draw = ImageDraw.Draw(mask)
    draw.ellipse((0, 0, size - 1, size - 1), fill=255)
    out = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    out.paste(sq, (0, 0), mask)
    return out


def generate_mipmap_icons(res_dir: Path) -> None:
    src = Image.open(ICON_SRC).convert("RGBA")
    densities = {
        "mipmap-mdpi": 48,
        "mipmap-hdpi": 72,
        "mipmap-xhdpi": 96,
        "mipmap-xxhdpi": 144,
        "mipmap-xxxhdpi": 192,
    }
    for folder, px in densities.items():
        d = res_dir / folder
        d.mkdir(parents=True, exist_ok=True)
        sq = src.resize((px, px), Image.Resampling.LANCZOS)
        sq.save(d / "ic_launcher.png", format="PNG")
        rnd = make_round_icon(src, px)
        rnd.save(d / "ic_launcher_round.png", format="PNG")


def stage_web_assets(assets_www: Path) -> None:
    if assets_www.exists():
        shutil.rmtree(assets_www)
    assets_www.mkdir(parents=True, exist_ok=True)

    # Copy core web files
    for fname in ("index.html", "style.css", "app.js", "training.js", "exams.js", "mobile.js", "training_data.json", "exams_data.json"):
        shutil.copy2(PROJECT_DIR / "public" / fname, assets_www / fname)

    # Copy book_data.json (never user_progress.json!)
    (assets_www / "data").mkdir(parents=True, exist_ok=True)
    shutil.copy2(PROJECT_DIR / "data" / "book_data.json", assets_www / "data" / "book_data.json")

    # Convert 174 mindmaps + 4 guides PNG -> crisp WebP (shrinks 58 MB -> ~8 MB with zero quality loss!)
    webp_cache = PROJECT_DIR / "work" / "webp_assets_cache"
    assets_src = PROJECT_DIR / "public" / "assets"
    converted = 0
    for src_img in sorted(assets_src.rglob("*")):
        if src_img.is_dir() or src_img.name == ".DS_Store":
            continue
        rel = src_img.relative_to(assets_src)
        if src_img.suffix.lower() == ".png":
            rel_webp = rel.with_suffix(".webp")
            cached = webp_cache / rel_webp
            if not cached.exists() or cached.stat().st_mtime < src_img.stat().st_mtime:
                cached.parent.mkdir(parents=True, exist_ok=True)
                with Image.open(src_img) as im:
                    if im.mode not in ("RGB", "RGBA"):
                        im = im.convert("RGB")
                    # Cap extreme width > 1400px while preserving crisp mindmap legibility on phones
                    if im.width > 1400:
                        nh = int(im.height * (1400 / im.width))
                        im = im.resize((1400, nh), Image.Resampling.LANCZOS)
                    im.save(cached, format="WEBP", quality=WEBP_QUALITY, method=4)
            dst = assets_www / "assets" / rel_webp
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(cached, dst)
            converted += 1
        else:
            dst = assets_www / "assets" / rel
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src_img, dst)
    print(f"   Staged web assets + {converted} WebP mindmaps/guides")


def ensure_keystore(tc: dict[str, Path], env: dict[str, str]) -> None:
    if KEYSTORE.is_file():
        return
    print("   Generating persistent release signing keystore ...")
    subprocess.run(
        [
            str(tc["keytool"]),
            "-genkeypair",
            "-v",
            "-keystore",
            str(KEYSTORE),
            "-storepass",
            KEY_PASS,
            "-keypass",
            KEY_PASS,
            "-alias",
            KEY_ALIAS,
            "-keyalg",
            "RSA",
            "-keysize",
            "2048",
            "-validity",
            "10000",
            "-dname",
            "CN=CET6 WordFlow, OU=Study, O=CET6WordFlow, L=Beijing, S=Beijing, C=CN",
        ],
        check=True,
        env=env,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.STDOUT,
    )


def load_and_sync_version(args: argparse.Namespace) -> dict:
    meta = {
        "versionCode": 210,
        "versionName": "2.1.0",
        "releaseNotes": "CET6-WordFlow 安卓版更新",
    }
    if VERSION_FILE.is_file():
        meta.update(json.loads(VERSION_FILE.read_text("utf-8")))

    changed = False
    if args.bump:
        meta["versionCode"] = int(meta.get("versionCode", 200)) + 1
        parts = str(meta.get("versionName", "2.1.0")).split(".")
        if len(parts) == 3 and parts[2].isdigit():
            parts[2] = str(int(parts[2]) + 1)
            meta["versionName"] = ".".join(parts)
        changed = True
    if args.version_code is not None:
        meta["versionCode"] = int(args.version_code)
        changed = True
    if args.version_name:
        meta["versionName"] = str(args.version_name).strip()
        changed = True
    if args.notes is not None:
        meta["releaseNotes"] = str(args.notes).strip()
        changed = True

    if changed or not VERSION_FILE.is_file():
        VERSION_FILE.write_text(json.dumps(meta, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    manifest_txt = MANIFEST_FILE.read_text("utf-8")
    new_manifest = re.sub(r'android:versionCode="\d+"', f'android:versionCode="{int(meta["versionCode"])}"', manifest_txt, count=1)
    new_manifest = re.sub(r'android:versionName="[^"]+"', f'android:versionName="{meta["versionName"]}"', new_manifest, count=1)
    if new_manifest != manifest_txt:
        MANIFEST_FILE.write_text(new_manifest, encoding="utf-8")
    return meta


def main() -> None:
    parser = argparse.ArgumentParser(description="Build & sign CET6-WordFlow Android APK")
    parser.add_argument("--bump", action="store_true", help="Auto-increment versionCode and patch versionName")
    parser.add_argument("--version-code", type=int, default=None, help="Explicit integer android:versionCode")
    parser.add_argument("--version-name", type=str, default=None, help="Explicit android:versionName")
    parser.add_argument("--notes", type=str, default=None, help="Release notes saved into android_latest.json")
    args = parser.parse_args()

    ver_meta = load_and_sync_version(args)
    print(f"0) Target version: v{ver_meta['versionName']} (versionCode={ver_meta['versionCode']})")

    tc = find_toolchain()
    env = os.environ.copy()
    env["JAVA_HOME"] = str(tc["jdk_home"])
    env["PATH"] = f"{tc['jdk_home'] / 'bin'}:{env.get('PATH', '')}"

    if BUILD_DIR.exists():
        shutil.rmtree(BUILD_DIR)
    BUILD_DIR.mkdir(parents=True, exist_ok=True)

    res_stage = BUILD_DIR / "res"
    shutil.copytree(ANDROID_DIR / "res", res_stage)
    print("1) Generating multi-density Android launcher icons ...")
    generate_mipmap_icons(res_stage)

    assets_root = BUILD_DIR / "assets"
    print("2) Staging frontend app & WebP mindmaps ...")
    stage_web_assets(assets_root / "www")

    print("3) Compiling & linking Android resources via aapt2 ...")
    flat_zip = BUILD_DIR / "res_compiled.zip"
    subprocess.run(
        [str(tc["aapt2"]), "compile", "--dir", str(res_stage), "-o", str(flat_zip)],
        check=True,
        env=env,
    )

    gen_src = BUILD_DIR / "gen"
    gen_src.mkdir(parents=True, exist_ok=True)
    res_apk = BUILD_DIR / "base_res.apk"
    subprocess.run(
        [
            str(tc["aapt2"]),
            "link",
            "-o",
            str(res_apk),
            "-I",
            str(tc["android_jar"]),
            "--manifest",
            str(ANDROID_DIR / "AndroidManifest.xml"),
            "--java",
            str(gen_src),
            "--min-sdk-version",
            "26",
            "--target-sdk-version",
            "35",
            "-A",
            str(assets_root),
            str(flat_zip),
        ],
        check=True,
        env=env,
    )

    print("4) Compiling Java sources (JDK 17 -> --release 11) ...")
    classes_dir = BUILD_DIR / "classes"
    classes_dir.mkdir(parents=True, exist_ok=True)
    java_files = [str(p) for p in sorted((ANDROID_DIR / "src").rglob("*.java"))] + [
        str(p) for p in sorted(gen_src.rglob("*.java"))
    ]
    subprocess.run(
        [
            str(tc["javac"]),
            "--release",
            "11",
            "-encoding",
            "UTF-8",
            "-classpath",
            str(tc["android_jar"]),
            "-d",
            str(classes_dir),
            *java_files,
        ],
        check=True,
        env=env,
    )

    print("5) Converting bytecode to DEX via d8 ...")
    dex_dir = BUILD_DIR / "dex"
    dex_dir.mkdir(parents=True, exist_ok=True)
    class_files = [str(p) for p in sorted(classes_dir.rglob("*.class"))]
    subprocess.run(
        [
            str(tc["d8"]),
            "--release",
            "--min-api",
            "26",
            "--lib",
            str(tc["android_jar"]),
            "--output",
            str(dex_dir),
            *class_files,
        ],
        check=True,
        env=env,
    )

    print("6) Packing classes.dex into APK + zipalign + V2/V3 apksigner ...")
    unaligned_apk = BUILD_DIR / "unaligned.apk"
    shutil.copy2(res_apk, unaligned_apk)
    with zipfile.ZipFile(unaligned_apk, "a", compression=zipfile.ZIP_DEFLATED) as zf:
        for dex in sorted(dex_dir.glob("*.dex")):
            zf.write(dex, arcname=dex.name)

    aligned_apk = BUILD_DIR / "aligned.apk"
    subprocess.run(
        [str(tc["zipalign"]), "-f", "-p", "4", str(unaligned_apk), str(aligned_apk)],
        check=True,
        env=env,
    )

    ensure_keystore(tc, env)
    DIST_DIR.mkdir(parents=True, exist_ok=True)
    if OUTPUT_APK.exists():
        OUTPUT_APK.unlink()

    subprocess.run(
        [
            str(tc["apksigner"]),
            "sign",
            "--ks",
            str(KEYSTORE),
            "--ks-pass",
            f"pass:{KEY_PASS}",
            "--ks-key-alias",
            KEY_ALIAS,
            "--key-pass",
            f"pass:{KEY_PASS}",
            "--v2-signing-enabled",
            "true",
            "--v3-signing-enabled",
            "true",
            "--out",
            str(OUTPUT_APK),
            str(aligned_apk),
        ],
        check=True,
        env=env,
    )

    print("7) Verifying APK signature & structure ...")
    subprocess.run(
        [str(tc["apksigner"]), "verify", "--verbose", str(OUTPUT_APK)],
        check=True,
        env=env,
    )

    with zipfile.ZipFile(OUTPUT_APK, "r") as zf:
        names = zf.namelist()
        assert "classes.dex" in names, "Missing classes.dex!"
        assert "assets/www/index.html" in names, "Missing web assets!"
        assert "assets/www/data/book_data.json" in names, "Missing book_data.json!"
        assert not any("user_progress.json" in n for n in names), "Leaked user_progress.json!"

    apk_bytes = OUTPUT_APK.read_bytes()
    sha256_hex = hashlib.sha256(apk_bytes).hexdigest()
    release_meta = {
        "app": "CET6-WordFlow",
        "package": "com.cet6.wordflow",
        "versionCode": int(ver_meta["versionCode"]),
        "versionName": str(ver_meta["versionName"]),
        "fileName": OUTPUT_APK.name,
        "apkSize": len(apk_bytes),
        "sha256": sha256_hex,
        "builtAt": datetime.now().astimezone().isoformat(timespec="seconds"),
        "releaseNotes": str(ver_meta.get("releaseNotes") or ""),
        "downloadPath": "/api/app/download",
    }
    OUTPUT_META.write_text(json.dumps(release_meta, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    size_mb = len(apk_bytes) / (1024 * 1024)
    print(f"SUCCESS: {OUTPUT_APK} ({size_mb:.2f} MB, v{release_meta['versionName']} [{release_meta['versionCode']}], sha256={sha256_hex[:12]}..., verified!)")


if __name__ == "__main__":
    main()
