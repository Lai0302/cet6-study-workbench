#!/usr/bin/env python3
import argparse
import asyncio
import gzip
import hashlib
import io
import json
import mimetypes
import os
import re
import secrets
import signal
import socket
import ssl
import subprocess
import sys
import tempfile
import threading
import time
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

try:
    import certifi

    if not os.environ.get("SSL_CERT_FILE"):
        os.environ["SSL_CERT_FILE"] = certifi.where()
    _SSL_CTX = ssl.create_default_context(cafile=certifi.where())
except Exception:
    _SSL_CTX = ssl.create_default_context()

import edge_tts

try:
    import pypdfium2 as pdfium  # type: ignore
except Exception:
    pdfium = None

BASE_DIR = Path(__file__).resolve().parent
PUBLIC_DIR = BASE_DIR / "public"
DATA_DIR = BASE_DIR / "data"
WORK_DIR = BASE_DIR / "work"
DIST_DIR = BASE_DIR / "dist"
ANDROID_APK_FILE = DIST_DIR / "六级全能备考台-安卓版.apk"
ANDROID_LATEST_FILE = DIST_DIR / "android_latest.json"
BOOK_FILE = DATA_DIR / "book_data.json"
PROGRESS_FILE = DATA_DIR / "user_progress.json"
SYNC_ID_FILE = DATA_DIR / "sync_identity.json"
PID_FILE = WORK_DIR / "server.pid"
LOG_FILE = WORK_DIR / "server.log"
CACHE_DIR = BASE_DIR / "audio_cache"
WORD_CACHE_DIR = CACHE_DIR / "words"
SENT_CACHE_DIR = CACHE_DIR / "sentences"
EXAM_CACHE_DIR = WORK_DIR / "exam_page_cache"


def _resolve_exam_dir() -> Path:
    env_dir = os.environ.get("CET6_EXAM_DIR")
    if env_dir:
        return Path(env_dir)
    bundled = BASE_DIR / "exams_pdf"
    if bundled.is_dir():
        return bundled
    parent_bundled = BASE_DIR.parent / "exams_pdf"
    if parent_bundled.is_dir():
        return parent_bundled
    return bundled


EXAM_DIR = _resolve_exam_dir()

EXAM_VOLUMES = {
    "2025_12": "2025年12月六级三套真题带答案解析.pdf",
    "2025_06": "2025年6月六级三套真题带答案解析.pdf",
    "2024_12": "2024年12月六级三套真题带答案解析.pdf",
    "2024_06": "2024年6月六级三套真题带答案解析.pdf",
    "self_eval": "就这样过英语六级 自我评测卷.pdf",
    "sprint_vol": "就这样过英语六级 刷题冲刺卷.pdf",
    "mock_vol": "就这样过英语六级 模拟预测卷.pdf",
    "special_pred": "就这样过英语六级 专项预测.pdf",
}

ALLOWED_VOICES = {
    "en-US-AndrewNeural",
    "en-US-AriaNeural",
    "en-US-GuyNeural",
    "en-US-JennyNeural",
    "en-GB-RyanNeural",
    "en-GB-SoniaNeural",
    "zh-CN-XiaoxiaoNeural",
    "zh-CN-YunxiNeural",
}

DEFAULT_VOICE = {"us": "en-US-AndrewNeural", "uk": "en-GB-RyanNeural"}

_key_locks: dict[str, threading.Lock] = {}
_key_locks_guard = threading.Lock()
_progress_lock = threading.Lock()
_pdfium_lock = threading.Lock()
_prefetch_inflight: set[str] = set()
_prefetch_guard = threading.Lock()
_prefetch_pool = ThreadPoolExecutor(max_workers=3)

_book_bytes_cache: bytes | None = None
_book_gzip_cache: bytes | None = None
_book_mtime: float = 0.0
_book_lock = threading.Lock()
_server_port: int = 8765

DISCOVERY_UDP_PORT = 48765
DISCOVERY_MAGIC = b"CET6_WORDFLOW_DISCOVER"
_sync_id_lock = threading.Lock()
_wifi_cache: dict = {"ts": 0.0, "info": None}


def normalize_pair_code(raw: str | None) -> str:
    return re.sub(r"[^0-9]", "", str(raw or ""))


def format_pair_code(norm: str) -> str:
    n = normalize_pair_code(norm)[:6]
    return n


def _generate_pair_code() -> str:
    return f"{secrets.randbelow(900000) + 100000:06d}"


def get_or_create_sync_identity(force_reset: bool = False) -> dict:
    with _sync_id_lock:
        if not force_reset and SYNC_ID_FILE.is_file():
            try:
                data = json.loads(SYNC_ID_FILE.read_text("utf-8"))
                code = normalize_pair_code(data.get("pairCode"))
                # Enforce pure 6-digit numeric pairing code (auto-upgrade legacy alphanumeric codes)
                if len(code) == 6:
                    if data.get("pairCode") != code:
                        data["pairCode"] = code
                        atomic_write(SYNC_ID_FILE, json.dumps(data, ensure_ascii=False, indent=2).encode("utf-8"))
                    return data
            except Exception:
                pass
        ident = {
            "pairCode": _generate_pair_code(),
            "deviceId": secrets.token_hex(8),
            "createdAt": int(time.time() * 1000),
        }
        atomic_write(SYNC_ID_FILE, json.dumps(ident, ensure_ascii=False, indent=2).encode("utf-8"))
        return ident


def verify_pair_code(candidate: str | None) -> bool:
    expected = normalize_pair_code(get_or_create_sync_identity().get("pairCode"))
    got = normalize_pair_code(candidate)
    return len(expected) == 6 and len(got) == 6 and secrets.compare_digest(expected, got)


def get_current_wifi_info() -> dict:
    """Detect current connected Wi-Fi SSID across Windows and macOS (cached 8s)."""
    now = time.time()
    if _wifi_cache["info"] is not None and now - _wifi_cache["ts"] < 8.0:
        return dict(_wifi_cache["info"])

    info = {"wifiName": "", "connected": False, "router": "", "exact": False}
    try:
        if sys.platform.startswith("win"):
            out = subprocess.check_output(
                ["netsh", "wlan", "show", "interfaces"],
                stderr=subprocess.DEVNULL,
                timeout=3,
            )
            txt = ""
            for enc in ("utf-8", "gbk", "mbcs", "latin-1"):
                try:
                    txt = out.decode(enc)
                    break
                except Exception:
                    continue
            for line in txt.splitlines():
                m = re.match(r"^\s*SSID\s*[:：]\s*(.+?)\s*$", line)
                if m and m.group(1).strip():
                    info["wifiName"] = m.group(1).strip()
                    info["connected"] = True
                    info["exact"] = True
                    break
        elif sys.platform == "darwin":
            # 1) Try networksetup -getairportnetwork en0
            try:
                out = subprocess.check_output(
                    ["networksetup", "-getairportnetwork", "en0"],
                    stderr=subprocess.DEVNULL,
                    timeout=2,
                ).decode("utf-8", errors="ignore")
                m = re.search(r"Current Wi-Fi Network:\s*(.+)", out)
                if m and m.group(1).strip():
                    info["wifiName"] = m.group(1).strip()
                    info["connected"] = True
                    info["exact"] = True
            except Exception:
                pass

            # 2) Inspect ipconfig getsummary en0 for active link + router + SSID
            try:
                summ = subprocess.check_output(
                    ["ipconfig", "getsummary", "en0"],
                    stderr=subprocess.DEVNULL,
                    timeout=2,
                ).decode("utf-8", errors="ignore")
                active = "LinkStatusActive : TRUE" in summ or "InterfaceType : WiFi" in summ
                rm = re.search(r"Router\s*:\s*([0-9.]+)", summ)
                if rm:
                    info["router"] = rm.group(1)
                if active:
                    info["connected"] = True
                sm = re.search(r"^\s*SSID\s*:\s*(.+?)\s*$", summ, re.M)
                if sm:
                    val = sm.group(1).strip()
                    if val and val != "<redacted>":
                        info["wifiName"] = val
                        info["exact"] = True
            except Exception:
                pass

            # 3) On macOS 15+ where SSID is redacted by OS privacy, read top preferred Wi-Fi network
            if info["connected"] and not info["wifiName"]:
                try:
                    pref = subprocess.check_output(
                        ["networksetup", "-listpreferredwirelessnetworks", "en0"],
                        stderr=subprocess.DEVNULL,
                        timeout=2,
                    ).decode("utf-8", errors="ignore")
                    lines = [ln.strip() for ln in pref.splitlines()[1:] if ln.strip()]
                    if lines:
                        info["wifiName"] = lines[0]
                        info["exact"] = False
                except Exception:
                    pass
    except Exception:
        pass

    _wifi_cache["ts"] = now
    _wifi_cache["info"] = dict(info)
    return info


def get_lan_ips() -> list[str]:
    ips: list[str] = []
    # Primary outbound route IP (works without Internet access, just reads OS routing table)
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        try:
            s.connect(("10.255.255.255", 1))
            ip = s.getsockname()[0]
            if ip and not ip.startswith("127.") and ip not in ips:
                ips.append(ip)
        finally:
            s.close()
    except Exception:
        pass
    try:
        for info in socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET):
            ip = info[4][0]
            if ip and not ip.startswith("127.") and not ip.startswith("169.254.") and ip not in ips:
                ips.append(ip)
    except Exception:
        pass
    return ips


def start_udp_discovery_responder(port: int) -> None:
    def _loop() -> None:
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        try:
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            if hasattr(socket, "SO_REUSEPORT"):
                try:
                    sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEPORT, 1)
                except Exception:
                    pass
            sock.bind(("", DISCOVERY_UDP_PORT))
            while True:
                data, addr = sock.recvfrom(512)
                if not data:
                    continue
                txt = data.decode("utf-8", errors="ignore").strip()
                if not txt.startswith("CET6_WORDFLOW_DISCOVER:"):
                    continue
                req_code = txt.split(":", 1)[1].strip()
                # Strict isolation: only reply when the phone's pairing code matches THIS computer!
                if not verify_pair_code(req_code):
                    continue
                ips = get_lan_ips()
                ip = ips[0] if ips else ""
                if ip:
                    wifi = get_current_wifi_info()
                    payload = json.dumps(
                        {
                            "app": "CET6-WordFlow",
                            "ip": ip,
                            "port": port,
                            "url": f"http://{ip}:{port}",
                            "host": socket.gethostname(),
                            "wifiName": wifi.get("wifiName", ""),
                        },
                        ensure_ascii=False,
                    ).encode("utf-8")
                    sock.sendto(payload, addr)
        except Exception:
            pass
        finally:
            try:
                sock.close()
            except Exception:
                pass

    t = threading.Thread(target=_loop, name="UdpDiscovery", daemon=True)
    t.start()


def merge_progress_dicts(server_prog: dict, client_prog: dict) -> dict:
    """Smart lossless bidirectional merge of two CET6-WordFlow progress objects."""
    s = server_prog if isinstance(server_prog, dict) else {}
    c = client_prog if isinstance(client_prog, dict) else {}
    s_ts = int(s.get("updatedAt") or 0)
    c_ts = int(c.get("updatedAt") or 0)
    primary, secondary = (c, s) if c_ts >= s_ts else (s, c)

    merged: dict = {}

    # 1. Word statuses: union of both, newer timestamp resolves same-word conflict
    statuses = dict(secondary.get("statuses") or {})
    statuses.update(primary.get("statuses") or {})
    merged["statuses"] = statuses

    # 2. Favorites: union so neither device loses starred words
    favs = {}
    for src in (secondary.get("favorites") or {}, primary.get("favorites") or {}):
        for k, v in src.items():
            if v:
                favs[k] = True
    merged["favorites"] = favs

    # 3. Lesson positions: keep furthest / newer per lesson
    lpos = dict(secondary.get("lessonPositions") or {})
    lpos.update(primary.get("lessonPositions") or {})
    merged["lessonPositions"] = lpos

    # 4. Daily stats: take max per day so neither device's counts drop
    dstats: dict = {}
    all_days = set((s.get("dailyStats") or {}).keys()) | set((c.get("dailyStats") or {}).keys())
    for day in all_days:
        a = (s.get("dailyStats") or {}).get(day) or {}
        b = (c.get("dailyStats") or {}).get(day) or {}
        dstats[day] = {
            "reviewed": max(int(a.get("reviewed") or 0), int(b.get("reviewed") or 0)),
            "mastered": max(int(a.get("mastered") or 0), int(b.get("mastered") or 0)),
            "fuzzy": max(int(a.get("fuzzy") or 0), int(b.get("fuzzy") or 0)),
        }
    merged["dailyStats"] = dstats

    # 5. Legacy ebbinghausDone + 1+7 ebbRecords: union per stage, keep earliest valid ts
    eb_done = dict(secondary.get("ebbinghausDone") or {})
    eb_done.update(primary.get("ebbinghausDone") or {})
    merged["ebbinghausDone"] = eb_done

    ebb_rec: dict = {}
    all_ebb_ids = set((s.get("ebbRecords") or {}).keys()) | set((c.get("ebbRecords") or {}).keys())
    for wid in all_ebb_ids:
        ra = (s.get("ebbRecords") or {}).get(wid) or {}
        rb = (c.get("ebbRecords") or {}).get(wid) or {}
        comb = {}
        for st in set(ra.keys()) | set(rb.keys()):
            va, vb = ra.get(st), rb.get(st)
            if va and vb:
                comb[st] = min(va, vb)
            elif va:
                comb[st] = va
            elif vb:
                comb[st] = vb
        if comb:
            ebb_rec[wid] = comb
    merged["ebbRecords"] = ebb_rec

    # 6. Sprint planChecklist: union of checked items
    pcl = {}
    for src in (secondary.get("planChecklist") or {}, primary.get("planChecklist") or {}):
        for k, v in src.items():
            if v:
                pcl[k] = True
    merged["planChecklist"] = pcl

    # 7. Training progress (writing, translation, listening, reading, exams, special)
    tr_s = s.get("training") or {}
    tr_c = c.get("training") or {}
    tr_p = primary.get("training") or {}
    tr_sec = secondary.get("training") or {}
    tr_out: dict = {}
    for k in (
        "writingDrafts",
        "translationDrafts",
        "listeningAnswers",
        "listeningScores",
        "readingAnswers",
        "readingScores",
        "clozeAnswers",
        "clozeScores",
        "longAnswers",
        "longScores",
        "masteredPhrases",
        "masteredSynonyms",
        "goldenDone",
        "specialDone",
    ):
        d = dict(tr_sec.get(k) or {})
        for dk, dv in (tr_p.get(k) or {}).items():
            if dv not in (None, "", False):
                d[dk] = dv
            elif dk not in d:
                d[dk] = dv
        tr_out[k] = d

    # Exam records: merge per paper, prefer submitted over unsubmitted
    ex_out: dict = {}
    ex_s = tr_s.get("examRecords") or {}
    ex_c = tr_c.get("examRecords") or {}
    for pid in set(ex_s.keys()) | set(ex_c.keys()):
        ra = ex_s.get(pid)
        rb = ex_c.get(pid)
        if ra and not rb:
            ex_out[pid] = ra
        elif rb and not ra:
            ex_out[pid] = rb
        elif ra and rb:
            if ra.get("submitted") and not rb.get("submitted"):
                ex_out[pid] = ra
            elif rb.get("submitted") and not ra.get("submitted"):
                ex_out[pid] = rb
            else:
                ex_out[pid] = rb if c_ts >= s_ts else ra
    tr_out["examRecords"] = ex_out

    # Merge Ear-Grind 2.0 persistent playback bookmarks & shuffle order
    eg_s = tr_s.get("earGrindMem") or {}
    eg_c = tr_c.get("earGrindMem") or {}
    if eg_s or eg_c:
        eg_pri, eg_sec = (eg_c, eg_s) if c_ts >= s_ts else (eg_s, eg_c)
        eg_merged = dict(eg_pri)
        bm_merged: dict = {}
        bm_s = eg_s.get("bookmarks") or {}
        bm_c = eg_c.get("bookmarks") or {}
        for bk in set(bm_s.keys()) | set(bm_c.keys()):
            ba = bm_s.get(bk)
            bb = bm_c.get(bk)
            if isinstance(ba, dict) and isinstance(bb, dict):
                bm_merged[bk] = bb if int(bb.get("updatedAt") or 0) >= int(ba.get("updatedAt") or 0) else ba
            elif isinstance(ba, dict):
                bm_merged[bk] = ba
            elif isinstance(bb, dict):
                bm_merged[bk] = bb
        eg_merged["bookmarks"] = bm_merged
        if not eg_merged.get("all10ShuffledIds") and eg_sec.get("all10ShuffledIds"):
            eg_merged["all10ShuffledIds"] = eg_sec.get("all10ShuffledIds")
        tr_out["earGrindMem"] = eg_merged

    merged["training"] = tr_out

    # 8. Last location from newest device
    if primary.get("lastLoc"):
        merged["lastLoc"] = dict(primary["lastLoc"])
    elif secondary.get("lastLoc"):
        merged["lastLoc"] = dict(secondary["lastLoc"])

    # 9. Settings: keep desktop display prefs on server, merge study prefs from newest
    base_settings = dict(s.get("settings") or {})
    new_settings = dict(primary.get("settings") or {})
    desktop_only_keys = ("stageWidthMode", "stageWidthPx", "cardScale")
    saved_desktop = {k: base_settings[k] for k in desktop_only_keys if k in base_settings}
    base_settings.update(new_settings)
    base_settings.update(saved_desktop)
    merged["settings"] = base_settings

    merged["updatedAt"] = max(s_ts, c_ts, int(time.time() * 1000))
    return merged


def _configure_stdio() -> None:
    WORK_DIR.mkdir(parents=True, exist_ok=True)
    # pythonw.exe on Windows starts with sys.stdout/sys.stderr as None
    if sys.stdout is None or sys.stderr is None:
        log_fh = open(LOG_FILE, "a", encoding="utf-8", errors="replace", buffering=1)
        if sys.stdout is None:
            sys.stdout = log_fh
        if sys.stderr is None:
            sys.stderr = log_fh
    else:
        for stream in (sys.stdout, sys.stderr):
            try:
                if hasattr(stream, "reconfigure"):
                    stream.reconfigure(encoding="utf-8", errors="replace")
            except Exception:
                pass


def get_key_lock(key: str) -> threading.Lock:
    with _key_locks_guard:
        lock = _key_locks.get(key)
        if lock is None:
            lock = threading.Lock()
            _key_locks[key] = lock
        return lock


def clean_word_for_tts(raw: str) -> str:
    s = (raw or "").strip()
    if "/" in s:
        s = s.split("/", 1)[0].strip()
    # Handle (a)esthetic -> aesthetic, ag(e)ing -> ageing, yog(ho)urt -> yoghurt
    s = re.sub(r"\(([^)]+)\)", r"\1", s)
    s = re.sub(r"[^A-Za-z0-9'\-\s.]", "", s)
    s = re.sub(r"\s+", " ", s).strip()
    return s


def sanitize_voice(voice: str | None, accent: str = "us") -> str:
    if voice and voice in ALLOWED_VOICES:
        return voice
    return DEFAULT_VOICE.get(accent, "en-US-AndrewNeural")


async def _edge_tts_bytes(text: str, voice: str) -> bytes:
    comm = edge_tts.Communicate(text, voice)
    chunks = []
    async for msg in comm.stream():
        if msg["type"] == "audio":
            chunks.append(msg["data"])
    return b"".join(chunks)


def generate_edge_tts(text: str, voice: str) -> bytes:
    return asyncio.run(_edge_tts_bytes(text, voice))


def fetch_youdao_word(word: str, accent: str) -> bytes | None:
    # type=2 US, type=1 UK
    t = 2 if accent == "us" else 1
    url = f"https://dict.youdao.com/dictvoice?audio={urllib.parse.quote(word)}&type={t}"
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=4.0, context=_SSL_CTX) as resp:
            if resp.status != 200:
                return None
            ctype = (resp.headers.get("Content-Type") or "").lower()
            data = resp.read()
            if len(data) < 900 or "html" in ctype or "text" in ctype:
                return None
            return data
    except Exception:
        return None


def atomic_write(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + f".{os.getpid()}.{threading.get_ident()}.tmp")
    tmp.write_bytes(data)
    last_err: Exception | None = None
    for _ in range(5):
        try:
            os.replace(tmp, path)
            return
        except PermissionError as exc:
            last_err = exc
            time.sleep(0.05)
    try:
        tmp.unlink(missing_ok=True)
    except Exception:
        pass
    if last_err:
        raise last_err


def get_or_create_word_audio(raw_word: str, accent: str, voice: str | None) -> bytes:
    accent = "uk" if accent == "uk" else "us"
    clean = clean_word_for_tts(raw_word)
    if not clean:
        raise ValueError("Empty word")
    tts_voice = sanitize_voice(voice, accent)
    key = hashlib.sha1(f"{accent}:{clean.lower()}".encode("utf-8")).hexdigest()
    cache_path = WORD_CACHE_DIR / accent / f"{key}.mp3"

    if cache_path.exists() and cache_path.stat().st_size > 500:
        return cache_path.read_bytes()

    lock = get_key_lock(str(cache_path))
    with lock:
        if cache_path.exists() and cache_path.stat().st_size > 500:
            return cache_path.read_bytes()
        data = None
        if re.fullmatch(r"[A-Za-z'\-]+", clean):
            data = fetch_youdao_word(clean, accent)
        if not data:
            data = generate_edge_tts(clean, tts_voice)
        if not data or len(data) < 300:
            raise RuntimeError("Failed to synthesize word audio")
        atomic_write(cache_path, data)
        return data


def get_or_create_sentence_audio(text: str, voice: str | None, accent: str = "us") -> bytes:
    clean = re.sub(r"\s+", " ", (text or "").strip())
    if not clean:
        raise ValueError("Empty sentence")
    tts_voice = sanitize_voice(voice, accent)
    key = hashlib.sha1(f"{tts_voice}:{clean}".encode("utf-8")).hexdigest()
    cache_path = SENT_CACHE_DIR / tts_voice / f"{key}.mp3"

    if cache_path.exists() and cache_path.stat().st_size > 500:
        return cache_path.read_bytes()

    lock = get_key_lock(str(cache_path))
    with lock:
        if cache_path.exists() and cache_path.stat().st_size > 500:
            return cache_path.read_bytes()
        data = generate_edge_tts(clean, tts_voice)
        if not data or len(data) < 300:
            raise RuntimeError("Failed to synthesize sentence audio")
        atomic_write(cache_path, data)
        return data


def _prefetch_task(kind: str, text: str, accent: str, voice: str) -> None:
    tag = f"{kind}:{accent}:{voice}:{text}"
    try:
        if kind == "word":
            get_or_create_word_audio(text, accent, voice)
        else:
            get_or_create_sentence_audio(text, voice, accent)
    except Exception:
        pass
    finally:
        with _prefetch_guard:
            _prefetch_inflight.discard(tag)


_apk_sha_lock = threading.Lock()
_apk_sha_cache: dict[str, object] = {"sig": None, "sha256": ""}


def get_hosted_android_release() -> dict:
    meta: dict = {}
    if ANDROID_LATEST_FILE.is_file():
        try:
            loaded = json.loads(ANDROID_LATEST_FILE.read_text("utf-8"))
            if isinstance(loaded, dict):
                meta = loaded
        except Exception:
            meta = {}

    if not ANDROID_APK_FILE.is_file():
        return {
            "ok": True,
            "available": False,
            "app": "CET6-WordFlow",
            "package": "com.cet6.wordflow",
            "versionCode": int(meta.get("versionCode") or 0),
            "versionName": str(meta.get("versionName") or ""),
            "releaseNotes": str(meta.get("releaseNotes") or ""),
            "apkSize": 0,
            "sha256": "",
            "downloadPath": "",
        }

    st = ANDROID_APK_FILE.stat()
    sig = (st.st_mtime_ns, st.st_size)
    with _apk_sha_lock:
        if _apk_sha_cache["sig"] == sig and _apk_sha_cache["sha256"]:
            sha_hex = str(_apk_sha_cache["sha256"])
        else:
            h = hashlib.sha256()
            with open(ANDROID_APK_FILE, "rb") as fh:
                while True:
                    chunk = fh.read(262144)
                    if not chunk:
                        break
                    h.update(chunk)
            sha_hex = h.hexdigest()
            _apk_sha_cache["sig"] = sig
            _apk_sha_cache["sha256"] = sha_hex

    return {
        "ok": True,
        "available": True,
        "app": str(meta.get("app") or "CET6-WordFlow"),
        "package": str(meta.get("package") or "com.cet6.wordflow"),
        "versionCode": int(meta.get("versionCode") or 0),
        "versionName": str(meta.get("versionName") or ""),
        "fileName": ANDROID_APK_FILE.name,
        "apkSize": st.st_size,
        "sha256": sha_hex,
        "builtAt": str(meta.get("builtAt") or ""),
        "releaseNotes": str(meta.get("releaseNotes") or ""),
        "downloadPath": "/api/app/download",
    }


def _render_pdf_page_pypdfium2(pdf_path: Path, page: int, dpi: int) -> bytes:
    assert pdfium is not None
    with _pdfium_lock:
        # Open via Python binary stream so Chinese Windows paths work 100% reliably
        with open(pdf_path, "rb") as fh:
            with pdfium.PdfDocument(fh) as doc:
                if page < 1 or page > len(doc):
                    raise ValueError("Page out of range")
                pdf_page = doc[page - 1]
                try:
                    bitmap = pdf_page.render(scale=dpi / 72.0)
                    pil_img = bitmap.to_pil()
                    if pil_img.mode != "RGB":
                        pil_img = pil_img.convert("RGB")
                    buf = io.BytesIO()
                    pil_img.save(buf, format="JPEG", quality=88, optimize=True)
                    return buf.getvalue()
                finally:
                    pdf_page.close()


def _render_pdf_page_pdftoppm(pdf_path: Path, page: int, dpi: int) -> bytes:
    with tempfile.TemporaryDirectory(dir=str(EXAM_CACHE_DIR)) as tmpdir:
        prefix = str(Path(tmpdir) / "pg")
        subprocess.run(
            [
                "pdftoppm",
                "-jpeg",
                "-jpegopt",
                "quality=88",
                "-r",
                str(dpi),
                "-f",
                str(page),
                "-l",
                str(page),
                str(pdf_path),
                prefix,
            ],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        generated = sorted(Path(tmpdir).glob("pg-*.jpg"))
        if not generated:
            raise RuntimeError("Failed to render PDF page")
        return generated[0].read_bytes()


def get_or_render_exam_page(vol: str, page: int, dpi: int = 140) -> bytes:
    fname = EXAM_VOLUMES.get(vol)
    if not fname:
        raise ValueError("Unknown exam volume")
    pdf_path = EXAM_DIR / fname
    if not pdf_path.is_file():
        raise FileNotFoundError(f"Exam PDF missing: {fname}")
    if page < 1 or page > 200:
        raise ValueError("Page out of range")
    dpi = 180 if dpi >= 170 else (110 if dpi <= 115 else 140)

    EXAM_CACHE_DIR.mkdir(parents=True, exist_ok=True)
    cache_path = EXAM_CACHE_DIR / f"{vol}_d{dpi}_p{page:03d}.jpg"
    if cache_path.exists() and cache_path.stat().st_size > 2000:
        return cache_path.read_bytes()

    lock = get_key_lock(str(cache_path))
    with lock:
        if cache_path.exists() and cache_path.stat().st_size > 2000:
            return cache_path.read_bytes()
        if pdfium is not None:
            data = _render_pdf_page_pypdfium2(pdf_path, page, dpi)
        else:
            data = _render_pdf_page_pdftoppm(pdf_path, page, dpi)
        atomic_write(cache_path, data)
        return data


def _prefetch_exam_page(vol: str, page: int, dpi: int) -> None:
    tag = f"exampage:{vol}:{dpi}:{page}"
    try:
        get_or_render_exam_page(vol, page, dpi)
    except Exception:
        pass
    finally:
        with _prefetch_guard:
            _prefetch_inflight.discard(tag)


def open_file_with_system_viewer(path: Path) -> None:
    if sys.platform.startswith("win"):
        os.startfile(str(path))  # type: ignore[attr-defined]
    elif sys.platform == "darwin":
        subprocess.Popen(["open", str(path)])
    else:
        subprocess.Popen(["xdg-open", str(path)])


def load_book_cached() -> tuple[bytes, bytes]:
    global _book_bytes_cache, _book_gzip_cache, _book_mtime
    mtime = BOOK_FILE.stat().st_mtime
    with _book_lock:
        if _book_bytes_cache is None or mtime != _book_mtime:
            raw = BOOK_FILE.read_bytes()
            _book_bytes_cache = raw
            _book_gzip_cache = gzip.compress(raw, compresslevel=6)
            _book_mtime = mtime
        assert _book_bytes_cache is not None and _book_gzip_cache is not None
        return _book_bytes_cache, _book_gzip_cache


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, format: str, *args) -> None:
        # Quiet static logs, print errors
        pass

    def _send_cors_headers(self) -> None:
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type, X-Sync-Pair")

    def _is_local_client(self) -> bool:
        ip = self.client_address[0] if self.client_address else ""
        return ip in ("127.0.0.1", "::1", "::ffff:127.0.0.1")

    def do_OPTIONS(self) -> None:
        self.send_response(HTTPStatus.NO_CONTENT)
        self._send_cors_headers()
        self.send_header("Content-Length", "0")
        self.end_headers()

    def _send_json(self, obj: object, status: int = 200) -> None:
        body = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self._send_cors_headers()
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _send_bytes(self, data: bytes, ctype: str, cache_control: str = "no-cache") -> None:
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", cache_control)
        self.send_header("Accept-Ranges", "bytes")
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self) -> None:
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path
        qs = urllib.parse.parse_qs(parsed.query)

        if path == "/api/health":
            self._send_json(
                {
                    "ok": True,
                    "app": "CET6-WordFlow",
                    "pid": os.getpid(),
                    "pdfEngine": "pypdfium2" if pdfium is not None else "pdftoppm",
                }
            )
            return

        if path == "/api/sync/info":
            ips = get_lan_ips()
            urls = [f"http://{ip}:{_server_port}" for ip in ips]
            mastered = 0
            updated_at = 0
            with _progress_lock:
                if PROGRESS_FILE.exists():
                    try:
                        p = json.loads(PROGRESS_FILE.read_text("utf-8"))
                        mastered = sum(1 for v in (p.get("statuses") or {}).values() if v == "mastered")
                        updated_at = int(p.get("updatedAt") or 0)
                    except Exception:
                        pass
            wifi = get_current_wifi_info()
            resp_obj = {
                "ok": True,
                "app": "CET6-WordFlow",
                "host": socket.gethostname(),
                "port": _server_port,
                "ips": ips,
                "urls": urls,
                "primaryUrl": urls[0] if urls else "",
                "wifiName": wifi.get("wifiName", ""),
                "wifiConnected": bool(wifi.get("connected")),
                "wifiExact": bool(wifi.get("exact")),
                "wifiRouter": wifi.get("router", ""),
                "mastered": mastered,
                "updatedAt": updated_at,
                "pairRequired": True,
            }
            # Only expose this computer's pairing code to the local desktop browser (never over LAN!)
            if self._is_local_client():
                resp_obj["pairCode"] = get_or_create_sync_identity().get("pairCode", "")
            self._send_json(resp_obj)
            return

        if path == "/api/book":
            if not BOOK_FILE.exists():
                self._send_json({"error": "book_data.json not found"}, 404)
                return
            raw, gz = load_book_cached()
            ae = (self.headers.get("Accept-Encoding") or "").lower()
            if "gzip" in ae:
                self.send_response(HTTPStatus.OK)
                self.send_header("Content-Type", "application/json; charset=utf-8")
                self.send_header("Content-Encoding", "gzip")
                self.send_header("Content-Length", str(len(gz)))
                self.send_header("Cache-Control", "no-cache")
                self.end_headers()
                self.wfile.write(gz)
            else:
                self._send_bytes(raw, "application/json; charset=utf-8")
            return

        if path == "/api/audio/word":
            text = (qs.get("text") or [""])[0]
            accent = (qs.get("accent") or ["us"])[0]
            voice = (qs.get("voice") or [""])[0] or None
            try:
                mp3 = get_or_create_word_audio(text, accent, voice)
                self._send_bytes(mp3, "audio/mpeg", "public, max-age=31536000")
            except Exception as exc:
                self._send_json({"error": str(exc)}, 500)
            return

        if path == "/api/audio/sentence":
            text = (qs.get("text") or [""])[0]
            accent = (qs.get("accent") or ["us"])[0]
            voice = (qs.get("voice") or [""])[0] or None
            try:
                mp3 = get_or_create_sentence_audio(text, voice, accent)
                self._send_bytes(mp3, "audio/mpeg", "public, max-age=31536000")
            except Exception as exc:
                self._send_json({"error": str(exc)}, 500)
            return

        if path == "/api/exam/page":
            vol = (qs.get("vol") or [""])[0]
            try:
                page = int((qs.get("page") or ["1"])[0])
                dpi = int((qs.get("dpi") or ["140"])[0])
                jpg = get_or_render_exam_page(vol, page, dpi)
                # Auto-prefetch next page in background for zero-latency flipping
                next_tag = f"exampage:{vol}:{dpi}:{page + 1}"
                with _prefetch_guard:
                    if next_tag not in _prefetch_inflight:
                        _prefetch_inflight.add(next_tag)
                        _prefetch_pool.submit(_prefetch_exam_page, vol, page + 1, dpi)
                self._send_bytes(jpg, "image/jpeg", "public, max-age=86400")
            except FileNotFoundError as exc:
                self._send_json({"error": str(exc)}, 404)
            except Exception as exc:
                self._send_json({"error": str(exc)}, 400)
            return

        if path == "/api/app/latest":
            self._send_json(get_hosted_android_release())
            return

        if path == "/api/app/download":
            if not ANDROID_APK_FILE.is_file():
                self._send_json({"ok": False, "error": "服务器尚未找到可用的安卓安装包"}, 404)
                return
            st = ANDROID_APK_FILE.stat()
            self.send_response(HTTPStatus.OK)
            self._send_cors_headers()
            self.send_header("Content-Type", "application/vnd.android.package-archive")
            self.send_header("Content-Length", str(st.st_size))
            self.send_header("Content-Disposition", 'attachment; filename="CET6-WordFlow.apk"')
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            with open(ANDROID_APK_FILE, "rb") as fh:
                while True:
                    chunk = fh.read(65536)
                    if not chunk:
                        break
                    self.wfile.write(chunk)
            return

        if path == "/api/progress":
            with _progress_lock:
                if PROGRESS_FILE.exists():
                    try:
                        data = json.loads(PROGRESS_FILE.read_text("utf-8"))
                    except Exception:
                        data = {}
                else:
                    data = {}
            self._send_json(data)
            return

        # Static file serving
        rel = "index.html" if path == "/" else path.lstrip("/")
        target = (PUBLIC_DIR / rel).resolve()
        try:
            target.relative_to(PUBLIC_DIR.resolve())
        except ValueError:
            self._send_json({"error": "Not found"}, 404)
            return
        if not target.is_file():
            self._send_json({"error": "Not found"}, 404)
            return

        ctype, _ = mimetypes.guess_type(str(target))
        if ctype is None:
            ctype = "application/octet-stream"
        if ctype.startswith("text/") or ctype == "application/javascript":
            ctype += "; charset=utf-8"
        cc = "public, max-age=86400" if "/assets/" in path else "no-cache"
        self._send_bytes(target.read_bytes(), ctype, cc)

    def do_POST(self) -> None:
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path
        length = int(self.headers.get("Content-Length") or 0)
        raw_body = self.rfile.read(length) if length > 0 else b"{}"
        try:
            body = json.loads(raw_body.decode("utf-8"))
        except Exception:
            self._send_json({"error": "Invalid JSON"}, 400)
            return

        if path == "/api/progress":
            with _progress_lock:
                atomic_write(PROGRESS_FILE, json.dumps(body, ensure_ascii=False, indent=2).encode("utf-8"))
            self._send_json({"ok": True})
            return

        if path == "/api/sync/reset-code":
            if not self._is_local_client():
                self._send_json({"error": "Only allowed from local computer"}, 403)
                return
            ident = get_or_create_sync_identity(force_reset=True)
            self._send_json({"ok": True, "pairCode": ident["pairCode"]})
            return

        if path == "/api/sync/merge":
            req_code = self.headers.get("X-Sync-Pair") or (body.get("pairCode") if isinstance(body, dict) else "")
            if not verify_pair_code(req_code):
                self._send_json(
                    {"ok": False, "error": "配对码不匹配，已阻止跨设备数据混合（请核对电脑端设置里的 6 位配对码）"},
                    403,
                )
                return
            client_prog = body.get("progress") if isinstance(body, dict) and isinstance(body.get("progress"), dict) else body
            with _progress_lock:
                server_prog = {}
                if PROGRESS_FILE.exists():
                    try:
                        server_prog = json.loads(PROGRESS_FILE.read_text("utf-8"))
                    except Exception:
                        server_prog = {}
                merged = merge_progress_dicts(server_prog, client_prog)
                atomic_write(PROGRESS_FILE, json.dumps(merged, ensure_ascii=False, indent=2).encode("utf-8"))
            mastered = sum(1 for v in (merged.get("statuses") or {}).values() if v == "mastered")
            fuzzy = sum(1 for v in (merged.get("statuses") or {}).values() if v == "fuzzy")
            favs = len(merged.get("favorites") or {})
            wifi = get_current_wifi_info()
            self._send_json(
                {
                    "ok": True,
                    "merged": merged,
                    "wifiName": wifi.get("wifiName", ""),
                    "host": socket.gethostname(),
                    "stats": {"mastered": mastered, "fuzzy": fuzzy, "favorites": favs},
                }
            )
            return

        if path == "/api/audio/prefetch":
            items = (body.get("items") or [])[:8]
            accent = "uk" if body.get("accent") == "uk" else "us"
            voice = sanitize_voice(body.get("voice"), accent)
            queued = 0
            for item in items:
                w = item.get("word")
                s = item.get("sentence")
                if w:
                    tag = f"word:{accent}:{voice}:{w}"
                    with _prefetch_guard:
                        if tag not in _prefetch_inflight:
                            _prefetch_inflight.add(tag)
                            _prefetch_pool.submit(_prefetch_task, "word", w, accent, voice)
                            queued += 1
                if s:
                    tag = f"sent:{accent}:{voice}:{s}"
                    with _prefetch_guard:
                        if tag not in _prefetch_inflight:
                            _prefetch_inflight.add(tag)
                            _prefetch_pool.submit(_prefetch_task, "sentence", s, accent, voice)
                            queued += 1
            self._send_json({"ok": True, "queued": queued})
            return

        if path == "/api/exam/prefetch":
            vol = str(body.get("vol") or "")
            dpi = int(body.get("dpi") or 140)
            pages = (body.get("pages") or [])[:4]
            queued = 0
            if vol in EXAM_VOLUMES:
                for p in pages:
                    try:
                        pn = int(p)
                    except Exception:
                        continue
                    tag = f"exampage:{vol}:{dpi}:{pn}"
                    with _prefetch_guard:
                        if tag not in _prefetch_inflight:
                            _prefetch_inflight.add(tag)
                            _prefetch_pool.submit(_prefetch_exam_page, vol, pn, dpi)
                            queued += 1
            self._send_json({"ok": True, "queued": queued})
            return

        if path == "/api/exam/open":
            vol = str(body.get("vol") or "")
            fname = EXAM_VOLUMES.get(vol)
            if not fname:
                self._send_json({"error": "Unknown volume"}, 400)
                return
            pdf_path = EXAM_DIR / fname
            if not pdf_path.is_file():
                self._send_json({"error": "PDF not found"}, 404)
                return
            try:
                open_file_with_system_viewer(pdf_path)
                self._send_json({"ok": True})
            except Exception as exc:
                self._send_json({"error": str(exc)}, 500)
            return

        self._send_json({"error": "Not found"}, 404)


def main() -> None:
    global _server_port
    _configure_stdio()
    parser = argparse.ArgumentParser(description="CET6-WordFlow local server")
    parser.add_argument("--host", default="0.0.0.0")
    parser.add_argument("--port", type=int, default=8765)
    args = parser.parse_args()
    _server_port = args.port

    WORD_CACHE_DIR.mkdir(parents=True, exist_ok=True)
    SENT_CACHE_DIR.mkdir(parents=True, exist_ok=True)
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    WORK_DIR.mkdir(parents=True, exist_ok=True)
    get_or_create_sync_identity()

    server = ThreadingHTTPServer((args.host, args.port), Handler)
    start_udp_discovery_responder(args.port)
    try:
        PID_FILE.write_text(str(os.getpid()), encoding="utf-8")
    except Exception:
        pass

    def handle_sig(signum, frame):
        threading.Thread(target=server.shutdown, daemon=True).start()

    signal.signal(signal.SIGINT, handle_sig)
    if hasattr(signal, "SIGTERM"):
        signal.signal(signal.SIGTERM, handle_sig)

    print(f"CET6-WordFlow running at http://{args.host}:{args.port} (pdf={EXAM_DIR})", flush=True)
    try:
        server.serve_forever()
    finally:
        _prefetch_pool.shutdown(wait=False)
        server.server_close()
        try:
            if PID_FILE.exists() and PID_FILE.read_text("utf-8").strip() == str(os.getpid()):
                PID_FILE.unlink(missing_ok=True)
        except Exception:
            pass


if __name__ == "__main__":
    main()
