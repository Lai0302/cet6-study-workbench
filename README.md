# CET6 Study Workbench · 英语六级全能备考台

[![Latest Release](https://img.shields.io/github/v/release/Lai0302/cet6-study-workbench?label=Android%20APK)](https://github.com/Lai0302/cet6-study-workbench/releases/latest)
[![Platform](https://img.shields.io/badge/Platform-macOS%20%7C%20Windows%20%7C%20Android-blue)](#快速开始-quick-start)

一套专为英语六级冲刺打造的 **全能本地+移动端备考工作台**：将高频词汇记忆、艾宾浩斯抗遗忘复习、锁屏后台「磨耳朵」、真题写作/听力/阅读特训与跨设备局域网无缝同步整合在同一个轻量工程里。

> 📖 **完整迭代历史与开发记录**：参见 [`CHANGELOG.md`](./CHANGELOG.md)

---

## 核心功能亮点

1. **词汇精准记忆台（Part 1 核心 2,158 词 + Part 2 基础词）**
   - 全部 Part 1 核心词均已补全贴近真实日常交际的**生活化场景例句与地道中文翻译**（共修复并补全 333 条），支持词以群记思维导图与派生词扩展朗读。
   - 对全书 OCR 识别词条做了系统校准与音标/词性清洗，配套标准英文发音（有道词典 + Edge Neural TTS 双引擎缓存）。
   - 支持**遮罩自测、模糊错词回炉、生词收藏夹、键盘极速快捷键**及电脑端**中央词卡展示宽度/字号自由调节**。

2. **艾宾浩斯抗遗忘打卡 + 备考日程面板**
   - 内置第 1/2/4/7/15 天动态复习提醒表与到期词一键回炉。

3. **「磨耳朵 2.0」随身后台听词台**
   - **断点进度记忆**：切回或重启自动回到上次听到的位置，支持一键「从头听」。
   - **双 10 单元全量模式**：支持 **`10单元汇总乱序`**（持久化洗牌，支持一键重新洗牌）与 **`10单元全量顺序`**（Unit 1–10 顺贯跟读）。
   - **沉浸式默认播报序列**：`🇬🇧 英音 → 🇺🇸 美音 → 🇨🇳 中文释义（桌面端神经语音）→ 📖 场景例句`；安卓端原生前台服务支持**锁屏 / 切微信 / 戴耳机持续后台播报**与线控切词。

4. **专项特训与真题阅卷台**
   - 集成六级写作（高分范文对照与点词朗读）、真题听力、选词/长篇/仔细阅读解析与本地真题 PDF 高清预览。

5. **手机 ↔ 电脑无感同步 + 一键自动更新**
   - **6 位数字配对码局域网 Wi-Fi 互传**：同一 Wi-Fi 下自动发现电脑并双向智能合并（只增不覆、按时间戳取最新，绝不与他人电脑串号）。
   - **双源一键更新**：手机端在设置内点击「检查新版本」，默认直连局域网电脑秒传最新版 APK，也可随时切换 **`GitHub Releases` 云端源**（已预置 `Lai0302/cet6-study-workbench`）。

---

## 快速开始 Quick Start

### 1. 安卓手机版（直接安装，开箱即用）
1. 前往 [**Releases 最新版本页**](https://github.com/Lai0302/cet6-study-workbench/releases/latest) 下载 `CET6-Study-Workbench-v*-android.apk` 并安装。
2. 以后无需再手动传安装包：在 App 内打开 **`⚙ 设置`** → **`应用版本与一键自动更新`** → 选择「局域网电脑」或「GitHub / 云端源」→ 点击 **`检查新版本`** 即可原地覆盖升级（完整保留学习进度）。

### 2. 电脑端本地运行（macOS / Windows / Linux）
需要 Python 3.10+（推荐 3.12）：

```bash
pip install edge-tts pypdfium2 pillow certifi
python server.py --host 0.0.0.0 --port 8765
```

浏览器打开 `http://127.0.0.1:8765` 即可使用（若配合局域网手机同步或局域网 OTA 推包，保持服务运行即可）。

- **可选真题 PDF 阅卷目录**：将 PDF 真题放入 `./exams_pdf/` 或通过环境变量指定 `CET6_EXAM_DIR=/path/to/your/exams_pdf`。
- **注意**：`data/user_progress.json`、音频缓存 `audio_cache/` 与本地配对密钥已在 `.gitignore` 中排除，不会泄露个人隐私数据。

---

## 自行重新打包与发布指南

- **打包安卓 APK 并生成 `dist/android_latest.json`**：
  ```bash
  python scripts/build_android_apk.py --bump --notes "本次更新说明"
  ```
- **发布新版本到 GitHub Releases（手机云端检查更新立即生效）**：
  ```bash
  python scripts/publish_github_release.py
  ```
- **打包独立免环境 Windows 便携压缩包**：
  ```bash
  python scripts/build_windows_package.py
  ```
