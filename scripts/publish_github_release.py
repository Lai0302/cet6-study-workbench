#!/usr/bin/env python3
"""
Publish the latest built Android APK + android_latest.json to GitHub Releases
so the mobile app's Cloud Update mode detects and downloads it directly.
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parent.parent
DIST_DIR = PROJECT_DIR / "dist"
STAGE_DIR = PROJECT_DIR / "work" / "release_stage"
APK_FILE = DIST_DIR / "六级全能备考台-安卓版.apk"
META_FILE = DIST_DIR / "android_latest.json"
DEFAULT_REPO = os.environ.get("CET6_GITHUB_REPO", "Lai0302/cet6-study-workbench")


def main() -> None:
    parser = argparse.ArgumentParser(description="Publish CET6 Study Workbench Android APK to GitHub Releases")
    parser.add_argument("--repo", default=DEFAULT_REPO, help="GitHub owner/repo")
    parser.add_argument("--replace", action="store_true", help="Replace existing release with same version tag if present")
    args = parser.parse_args()

    if not APK_FILE.is_file():
        raise FileNotFoundError(f"APK not found: {APK_FILE}. Run scripts/build_android_apk.py first.")
    if not META_FILE.is_file():
        raise FileNotFoundError(f"Release metadata not found: {META_FILE}. Run scripts/build_android_apk.py first.")

    meta = json.loads(META_FILE.read_text("utf-8"))
    ver_name = str(meta["versionName"]).strip().lstrip("vV")
    ver_code = int(meta["versionCode"])
    sha256 = str(meta["sha256"]).strip()
    apk_mb = int(meta["apkSize"]) / (1024 * 1024)
    tag = f"v{ver_name}"

    if STAGE_DIR.exists():
        shutil.rmtree(STAGE_DIR)
    STAGE_DIR.mkdir(parents=True, exist_ok=True)
    ascii_apk = STAGE_DIR / f"CET6-Study-Workbench-{tag}-android.apk"
    shutil.copy2(APK_FILE, ascii_apk)
    meta_copy = STAGE_DIR / "android_latest.json"
    shutil.copy2(META_FILE, meta_copy)

    notes_file = STAGE_DIR / "RELEASE_NOTES.md"
    notes_body = (
        f"## 英语六级全能备考台（CET6 Study Workbench）{tag}\n\n"
        f"{meta.get('releaseNotes', '')}\n\n"
        f"### 安装包校验信息（App 自动更新会自动读取）\n"
        f"- **版本号**: `{tag}` (versionCode: {ver_code})\n"
        f"- **文件体积**: {apk_mb:.2f} MB\n"
        f"- **校验码**: sha256: {sha256}\n\n"
        f"> 安卓用户直接下载下方 `.apk` 覆盖安装，或已在 App 内打开 **⚙ 设置 → ⬆️ 应用版本与一键自动更新 → 云端源** 直接检测升级（完整保留学习进度）。\n"
    )
    notes_file.write_text(notes_body, encoding="utf-8")

    # Check whether tag release already exists
    view_res = subprocess.run(
        ["gh", "release", "view", tag, "--repo", args.repo],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    if view_res.returncode == 0:
        if not args.replace:
            raise RuntimeError(f"Release {tag} already exists on {args.repo}. Pass --replace or bump version first.")
        subprocess.run(["gh", "release", "delete", tag, "--repo", args.repo, "--yes", "--cleanup-tag"], check=True)

    cmd = [
        "gh",
        "release",
        "create",
        tag,
        str(ascii_apk),
        str(meta_copy),
        "--repo",
        args.repo,
        "--title",
        f"英语六级全能备考台 {tag} (Android APK)",
        "--notes-file",
        str(notes_file),
    ]
    subprocess.run(cmd, check=True)
    print(f"PUBLISHED_OK: https://github.com/{args.repo}/releases/tag/{tag}")


if __name__ == "__main__":
    main()
