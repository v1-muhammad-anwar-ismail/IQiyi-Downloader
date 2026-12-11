# -*- coding: utf-8 -*-
# Module: iQIYI-Downloader (Integrated CLI for N_m3u8DL-RE v0.6.0 + MKVToolNix + Subtitle-Downloader)
# Original Authors: CrymanChen (v1.1)

import argparse
from dataclasses import dataclass
import gzip
from hashlib import md5
from http.cookiejar import MozillaCookieJar
import json
import os
from pathlib import Path
import re
import shlex
import shutil
import subprocess
import sys
import time
from typing import Any, Optional
from urllib.parse import unquote, urlencode, urljoin
import warnings

import colorama
from colorama import Fore, Style

warnings.filterwarnings("ignore", message="urllib3 .* doesn't match a supported version!")
import requests


if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

colorama.init()

if getattr(sys, "frozen", False):
    _EXE_DIR = Path(sys.executable).resolve().parent
    SCRIPT_DIR = _EXE_DIR
    ROOT_DIR = _EXE_DIR if (_EXE_DIR / "paths.json").is_file() else _EXE_DIR.parent
else:
    SCRIPT_DIR = Path(__file__).resolve().parent
    ROOT_DIR = SCRIPT_DIR.parent

DEFAULT_PATHS_FILE = ROOT_DIR / "paths.json"

SUBTITLE_EXTENSIONS = {".srt", ".ass", ".ssa", ".vtt"}

# Map Subtitle-Downloader codes / common aliases -> (mkvmerge BCP47/ISO tag, display name)
SUBTITLE_LANG_MAP = {
    "id": ("id", "Indonesian"),
    "ind": ("id", "Indonesian"),
    "bahasa indonesia": ("id", "Indonesian"),
    "en": ("en", "English"),
    "eng": ("en", "English"),
    "bahasa inggris": ("en", "English"),
    "zh-hans": ("zh-Hans", "Chinese (Simplified)"),
    "mandarin sederhana": ("zh-Hans", "Chinese (Simplified)"),
    "zh-hant": ("zh-Hant", "Chinese (Traditional)"),
    "mandarin tradisional": ("zh-Hant", "Chinese (Traditional)"),
    "zh-hk": ("zh-HK", "Chinese (Cantonese)"),
    "zh": ("zh", "Chinese"),
    "chi": ("zh", "Chinese"),
    "zho": ("zh", "Chinese"),
    "ms": ("ms", "Malay"),
    "msa": ("ms", "Malay"),
    "may": ("ms", "Malay"),
    "bahasa malay": ("ms", "Malay"),
    "vi": ("vi", "Vietnamese"),
    "vie": ("vi", "Vietnamese"),
    "bahasa vietnam": ("vi", "Vietnamese"),
    "th": ("th", "Thai"),
    "tha": ("th", "Thai"),
    "bahasa thailand": ("th", "Thai"),
    "ko": ("ko", "Korean"),
    "kor": ("ko", "Korean"),
    "bahasa korea": ("ko", "Korean"),
    "ja": ("ja", "Japanese"),
    "jpn": ("ja", "Japanese"),
    "bahasa jepang": ("ja", "Japanese"),
    "es": ("es", "Spanish"),
    "spa": ("es", "Spanish"),
    "bahasa spanyol": ("es", "Spanish"),
    "ar": ("ar", "Arabic"),
    "ara": ("ar", "Arabic"),
    "bahasa arab": ("ar", "Arabic"),
    "pt": ("pt", "Portuguese"),
    "por": ("pt", "Portuguese"),
    "bahasa portugis": ("pt", "Portuguese"),
    "fr": ("fr", "French"),
    "fra": ("fr", "French"),
    "bahasa prancis": ("fr", "French"),
    "de": ("de", "German"),
    "deu": ("de", "German"),
    "ru": ("ru", "Russian"),
    "rus": ("ru", "Russian"),
}

LID_SUB_MAP = {
    "1": ("zh-Hans", "Chinese (Simplified)"),
    "2": ("zh-Hant", "Chinese (Traditional)"),
    "3": ("en", "English"),
    "4": ("ko", "Korean"),
    "5": ("ja", "Japanese"),
    "6": ("fr", "French"),
    "7": ("de", "German"),
    "8": ("ru", "Russian"),
    "18": ("th", "Thai"),
    "21": ("ms", "Malay"),
    "23": ("vi", "Vietnamese"),
    "24": ("id", "Indonesian"),
    "26": ("es", "Spanish"),
    "27": ("pt", "Portuguese"),
    "28": ("ar", "Arabic"),
    "143": ("pt", "Portuguese"),
}

AUDIO_NAME_LANG_MAP = {
    "普通话": ("zh", "Mandarin"),
    "国语": ("zh", "Mandarin"),
    "bahasa mandarin": ("zh", "Mandarin"),
    "粤语": ("zh-HK", "Cantonese"),
    "英语": ("en", "English"),
    "english": ("en", "English"),
    "bahasa inggris": ("en", "English"),
    "日语": ("ja", "Japanese"),
    "japanese": ("ja", "Japanese"),
    "bahasa jepang": ("ja", "Japanese"),
    "韩语": ("ko", "Korean"),
    "korean": ("ko", "Korean"),
    "bahasa korea": ("ko", "Korean"),
    "泰语": ("th", "Thai"),
    "thai": ("th", "Thai"),
    "bahasa thailand": ("th", "Thai"),
    "印尼语": ("id", "Indonesian"),
    "indonesian": ("id", "Indonesian"),
    "bahasa indonesia": ("id", "Indonesian"),
    "越南语": ("vi", "Vietnamese"),
    "vietnamese": ("vi", "Vietnamese"),
    "bahasa vietnam": ("vi", "Vietnamese"),
    "马来语": ("ms", "Malay"),
    "malay": ("ms", "Malay"),
    "bahasa malay": ("ms", "Malay"),
    "bahasa portugis": ("pt", "Portuguese"),
    "portuguese": ("pt", "Portuguese"),
    "bahasa spanyol": ("es", "Spanish"),
    "bahasa prancis": ("fr", "French"),
    "bahasa arab": ("ar", "Arabic"),
}

AUDIO_LID_MAP = {
    "1": ("zh", "Mandarin"),
    "2": ("zh-HK", "Cantonese"),
    "3": ("en", "English"),
    "4": ("ko", "Korean"),
    "5": ("ja", "Japanese"),
    "6": ("fr", "French"),
    "18": ("th", "Thai"),
    "21": ("ms", "Malay"),
    "23": ("vi", "Vietnamese"),
    "24": ("id", "Indonesian"),
    "26": ("es", "Spanish"),
    "27": ("pt", "Portuguese"),
    "28": ("ar", "Arabic"),
    "143": ("pt", "Portuguese"),
}

BID_LABELS = {
    800: ("2160p (4K)", 800),
    700: ("1440p (2K)", 700),
    610: ("1080p50", 610),
    600: ("1080p", 600),
    500: ("720p/1080p", 500),
    300: ("540p/720p", 300),
    200: ("480p", 200),
    100: ("360p", 100),
}

DEFAULT_HEADERS = {
    "Accept": "application/json, text/javascript",
    "Accept-Language": "zh-CN,zh;q=0.9,en-US;q=0.8,en;q=0.7,id;q=0.6",
    "Cache-Control": "no-cache",
    "Connection": "keep-alive",
    "DNT": "1",
    "Origin": "https://www.iq.com",
    "Pragma": "no-cache",
    "Sec-Fetch-Dest": "empty",
    "Sec-Fetch-Mode": "cors",
    "Sec-Fetch-Site": "same-site",
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
    ),
}


@dataclass
class TrackInfo:
    """Normalized metadata for a single video or audio stream entry from iQIYI dash JSON."""

    index: int
    kind: str
    bid: int
    res_label: str
    res_score: int
    codec_label: str
    is_hevc: bool
    size_bytes: int
    fps: int
    name: str
    lid: Any
    is_drm: bool
    drm_reason: str
    source_type: str
    payload: str
    raw: dict[str, Any]


def resolve_binary(configured: str, fallback_names: tuple[str, ...]) -> Optional[Path]:
    """Resolve an executable path from config, local dir, or system PATH."""
    if configured:
        cand = Path(configured)
        if cand.is_file():
            return cand
        found = shutil.which(configured)
        if found:
            return Path(found)
    for name in fallback_names:
        local = ROOT_DIR / name
        if local.is_file():
            return local
        found = shutil.which(name)
        if found:
            return Path(found)
    return None


def format_cmd(cmd: list[str]) -> str:
    """Format a subprocess argv list safely for Windows or POSIX console display."""
    if os.name == "nt":
        return subprocess.list2cmdline(cmd)
    return shlex.join(cmd)


def load_paths_config(config_path: Optional[Path] = None) -> dict[str, str]:
    """Load tool and directory paths from paths.json with cross-platform defaults."""
    exe_ext = ".exe" if os.name == "nt" else ""
    re_subdir = (
        ROOT_DIR / "N_m3u8DL-RE_v0.6.0-beta_win-x64_20260629" / f"N_m3u8DL-RE{exe_ext}"
    )
    defaults = {
        "base_dir": str(ROOT_DIR),
        "n_m3u8dl_re": str(re_subdir if re_subdir.is_file() else ROOT_DIR / f"N_m3u8DL-RE{exe_ext}"),
        "ffmpeg": str(ROOT_DIR / f"ffmpeg{exe_ext}"),
        "mkvmerge": str(ROOT_DIR / f"mkvmerge{exe_ext}"),
        "iqiyi_downloader": str(SCRIPT_DIR / "iqiyi.py"),
        "subtitle_downloader": str(
            ROOT_DIR / "Subtitle-Downloader-main" / "subtitle_downloader.py"
        ),
        "cmd5x_js": str(
            ROOT_DIR / "Subtitle-Downloader-main" / "services" / "iqiyi" / "cmd5x.js"
        ),
        "subtitle_downloads_dir": str(
            ROOT_DIR / "Subtitle-Downloader-main" / "downloads"
        ),
        "subtitle_cookies_file": str(
            ROOT_DIR / "Subtitle-Downloader-main" / "cookies" / "www.iq.com_cookies.txt"
        ),
        "output_dir": str(ROOT_DIR / "downloads"),
    }

    target = config_path or DEFAULT_PATHS_FILE
    if target.is_file():
        with target.open("r", encoding="utf-8") as fh:
            loaded = json.load(fh)
        defaults.update({k: str(v) for k, v in loaded.items() if v})

    # Ensure child subprocesses find local binaries on PATH when present.
    extra_dirs = []
    for key in ("ffmpeg", "mkvmerge", "n_m3u8dl_re"):
        exe_path = Path(defaults[key])
        if exe_path.is_file():
            extra_dirs.append(str(exe_path.parent))
    if extra_dirs:
        current_path = os.environ.get("PATH", "")
        os.environ["PATH"] = os.pathsep.join(extra_dirs + [current_path])

    return defaults


def format_bytes(num_bytes: int) -> str:
    """Format byte size into a compact human-readable string."""
    if not num_bytes or num_bytes <= 0:
        return "-"
    size = float(num_bytes)
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if size < 1024.0:
            return f"{size:.2f} {unit}"
        size /= 1024.0
    return f"{size:.2f} PB"


def load_netscape_cookies(cookie_file: Path) -> dict[str, str]:
    """Load cookies from a Netscape cookies.txt file into a dict."""
    jar = MozillaCookieJar(str(cookie_file))
    jar.load(ignore_discard=True, ignore_expires=True)
    return {c.name: c.value for c in jar}


def _log_dash_response(resp: requests.Response, elapsed_ms: int) -> None:
    """Print colorized status code and latency for a DASH request."""
    if resp.status_code == 200:
        status_color = Fore.GREEN + str(resp.status_code) + Style.RESET_ALL
    elif resp.status_code == 404:
        status_color = Fore.LIGHTBLACK_EX + str(resp.status_code) + Style.RESET_ALL
    else:
        status_color = Fore.RED + str(resp.status_code) + Style.RESET_ALL

    if elapsed_ms <= 200:
        time_color = Fore.GREEN + str(elapsed_ms) + Style.RESET_ALL
    elif elapsed_ms <= 460:
        time_color = Fore.YELLOW + str(elapsed_ms) + Style.RESET_ALL
    else:
        time_color = Fore.RED + str(elapsed_ms) + Style.RESET_ALL

    print(f"\nDash response -> Status: {status_color}, Time: {time_color} ms")


def _extract_iq_uid(cookies: dict[str, str]) -> str:
    """Extract numeric iQIYI user ID from I00002 JSON, P00003, or pspStatusUid."""
    i2_raw = cookies.get("I00002")
    if i2_raw:
        try:
            uid = json.loads(unquote(i2_raw)).get("data", {}).get("uid")
            if uid:
                return str(uid)
        except Exception:
            pass
    return str(cookies.get("P00003") or cookies.get("pspStatusUid") or "0")


def _fetch_vip_ut_list(
    session: requests.Session, mode: str, lang: str, qc005: str, uid: str
) -> list[str]:
    """Query iq.com VIP type codes for dash ut parameters."""
    if not uid or uid == "0":
        return ["0"]
    try:
        resp = session.get(
            "https://pcw-api.iq.com/api/vtype",
            params={
                "batch": 1,
                "platformId": 3,
                "modeCode": mode,
                "langCode": lang,
                "deviceId": qc005,
            },
            timeout=15,
        )
        if resp.ok:
            vips = [
                str(item["vipType"])
                for item in (resp.json().get("data", {}).get("all_vip") or [])
                if "vipType" in item
            ]
            if vips:
                return vips
    except Exception:
        pass
    return ["0"]


def _request_iq_dash(
    session: requests.Session,
    cmd5x_js: Path,
    node_exe: str,
    tvid: Any,
    vid: str,
    bid: str,
    ptid: str,
    uid: str,
    qc005: str,
    dfp: str,
    mode: str,
    lang: str,
    ut_list: list[str],
    prefer_hevc: bool,
    lid: str = "",
) -> tuple[dict[str, Any], int]:
    """Sign and fetch one iQIYI /dash payload for a specific bid and optional audio lid."""
    tm = int(time.time() * 1000)
    auth_key = md5(f"d41d8cd98f00b204e9800998ecf8427e{tm}{tvid}".encode()).hexdigest()
    prio = {"ff": "", "code": 1} if prefer_hevc else {"ff": "f4v", "code": 2}
    query: list[tuple[str, Any]] = [
        ("tvid", tvid),
        ("bid", bid),
        ("ds", 1),
        ("vid", vid),
        ("src", ptid),
        ("vt", 0),
        ("rs", 1),
        ("uid", uid),
        ("ori", "pcw"),
        ("ps", 1),
        ("k_uid", qc005),
        ("pt", 0),
        ("d", 0),
        ("s", ""),
        ("lid", lid),
        ("slid", 0),
        ("cf", ""),
        ("ct", ""),
        ("authKey", auth_key),
        ("k_tag", 1),
        ("ost", 0),
        ("ppt", 0),
        ("dfp", dfp),
        ("prio", json.dumps(prio, separators=(",", ":"))),
        ("k_err_retries", 0),
        ("up", ""),
        ("su", 2),
        ("applang", lang),
        ("sver", 2),
        ("X-USER-MODE", mode),
        ("qd_v", 2),
        ("tm", tm),
        ("qdy", "a"),
        ("qds", 0),
        ("k_ft1", "143486267424900"),
        ("k_ft4", "1581060"),
        ("k_ft7", "4"),
        ("k_ft5", "1"),
        ("bop", json.dumps({"version": "10.0", "dfp": dfp}, separators=(",", ":"))),
    ]
    for ut in ut_list:
        query.append(("ut", ut))

    dash_path = "/dash?" + urlencode(query)
    vf = subprocess.check_output(
        [node_exe, str(cmd5x_js).replace("\\", "/"), dash_path]
    ).decode("utf-8").strip()
    dash_url = f"https://cache-video.iq.com{dash_path}&vf={vf}"

    start_time = time.time()
    resp = session.get(dash_url, timeout=20)
    elapsed_ms = int((time.time() - start_time) * 1000)
    resp.raise_for_status()
    return resp.json(), elapsed_ms


def resolve_iq_play_url(
    play_url: str,
    paths: dict[str, str],
    cookie_file: Optional[Path] = None,
    prefer_hevc: bool = True,
    fetch_all_bids: bool = True,
) -> tuple[dict[str, Any], str, dict[str, Any]]:
    """Resolve an iq.com/play/... URL into (dash_json, suggested_name, iq_ctx)."""
    session = requests.Session()
    session.headers.update(
        {
            "User-Agent": DEFAULT_HEADERS["User-Agent"],
            "Referer": "https://www.iq.com/",
            "Origin": "https://www.iq.com",
        }
    )

    cookies: dict[str, str] = {}
    if cookie_file and cookie_file.is_file():
        cookies = load_netscape_cookies(cookie_file)
        session.cookies.update(cookies)
        print(
            Fore.CYAN
            + f"Using cookies from: {cookie_file.name} ({len(cookies)} entries)"
            + Style.RESET_ALL
        )
    else:
        print(
            Fore.YELLOW
            + f"[INFO] File cookies belum ada di: {paths['subtitle_cookies_file']}"
            + Style.RESET_ALL
        )

    print(Fore.CYAN + f"Fetching episode page: {play_url}" + Style.RESET_ALL)
    page_resp = session.get(play_url, timeout=20)
    page_resp.raise_for_status()

    match = re.search(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', page_resp.text)
    if not match:
        match = re.search(r'(\{"props":\{.*\})', page_resp.text)
    if not match:
        raise ValueError("Gagal mengekstrak metadata __NEXT_DATA__ dari halaman iq.com.")

    page_data = json.loads(match.group(1))
    next_props = page_data.get("props", {})
    cur = next_props.get("initialState", {}).get("play", {}).get("curVideoInfo", {})
    vid = cur.get("vid")
    tvid = cur.get("tvId") or cur.get("qipuId")
    if not vid or not tvid:
        raise ValueError("Metadata vid/tvId tidak ditemukan di halaman iq.com.")

    ptid = (
        next_props.get("initialProps", {}).get("pageProps", {}).get("ptid")
        or "04022001010011000000"
    )
    album_name = str(cur.get("albumName") or cur.get("name") or "iqiyi").strip()
    order = cur.get("order")
    safe_album = re.sub(r'[\\/:*?"<>|]+', "", album_name).replace(" ", ".")
    suggested_name = (
        f"{safe_album}.E{int(order):02d}" if order is not None else safe_album
    )
    print(
        Fore.GREEN
        + f"Resolved: {album_name} (Ep {order}) | tvId={tvid} | vid={vid}"
        + Style.RESET_ALL
    )

    all_cookies = session.cookies.get_dict()
    all_cookies.update(cookies)
    qc005 = all_cookies.get("QC005", "")
    dfp = all_cookies.get("__dfp", "")
    mode = all_cookies.get("mod", "id")
    lang = all_cookies.get("lang", "id_id")
    uid = _extract_iq_uid(all_cookies)
    ut_list = _fetch_vip_ut_list(session, mode=mode, lang=lang, qc005=qc005, uid=uid)

    if not dfp:
        print(
            Fore.YELLOW
            + "[PERINGATAN] Cookie '__dfp' tidak ditemukan. iq.com biasanya menolak permintaan /dash tanpa cookies browser (www.iq.com_cookies.txt)."
            + Style.RESET_ALL
        )

    cmd5x_js = Path(paths["cmd5x_js"])
    if not cmd5x_js.is_file() and getattr(sys, "_MEIPASS", None):
        bundled_cmd5x = Path(sys._MEIPASS) / "cmd5x.js"
        if bundled_cmd5x.is_file():
            cmd5x_js = bundled_cmd5x

    node_exe = shutil.which("node")
    if not node_exe:
        default_node = Path(r"C:\Program Files\nodejs\node.exe")
        if default_node.is_file():
            node_exe = str(default_node)

    if not node_exe or not cmd5x_js.is_file():
        raise FileNotFoundError(
            f"Node.js atau cmd5x.js tidak ditemukan (node={node_exe}, cmd5x={cmd5x_js})."
        )

    # First query bid=0 to discover all available resolution bids and subtitle list.
    dash_json, elapsed_ms = _request_iq_dash(
        session, cmd5x_js, node_exe, tvid, vid, "0", ptid, uid, qc005, dfp,
        mode, lang, ut_list, prefer_hevc,
    )
    data_obj = dash_json.get("data") or {}
    program = data_obj.get("program")
    iq_ctx: dict[str, Any] = {
        "session": session,
        "cmd5x_js": cmd5x_js,
        "node_exe": node_exe,
        "tvid": tvid,
        "vid": vid,
        "ptid": ptid,
        "uid": uid,
        "qc005": qc005,
        "dfp": dfp,
        "mode": mode,
        "lang": lang,
        "ut_list": ut_list,
        "prefer_hevc": prefer_hevc,
        "dd": str(data_obj.get("dd") or "http://data.video.iqiyi.com/videos"),
    }
    if not isinstance(program, dict):
        print(f"\nDash response -> Time: {elapsed_ms} ms")
        return dash_json, suggested_name, iq_ctx

    # Collect per-bid payloads (highest resolution first) so m3u8/m3u8Url/mpdUrl are populated.
    bids = sorted(
        {str(v.get("bid")) for v in (program.get("video") or []) if v.get("bid")},
        key=lambda b: int(b),
        reverse=True,
    )
    merged_videos: list[dict[str, Any]] = []
    seen_keys: set[tuple[Any, ...]] = set()
    for bid in bids:
        bid_json, bid_ms = _request_iq_dash(
            session, cmd5x_js, node_exe, tvid, vid, bid, ptid, uid, qc005, dfp,
            mode, lang, ut_list, prefer_hevc,
        )
        elapsed_ms = bid_ms
        bid_prog = (bid_json.get("data") or {}).get("program") or {}
        for v in bid_prog.get("video") or []:
            has_manifest = bool(v.get("m3u8") or v.get("m3u8Url") or v.get("mpdUrl"))
            if not has_manifest:
                continue
            key = (v.get("bid"), v.get("ff"), v.get("vid"))
            if key not in seen_keys:
                seen_keys.add(key)
                merged_videos.append(v)
        if not fetch_all_bids and any(
            not v.get("drm") and (v.get("m3u8") or v.get("m3u8Url") or v.get("mpdUrl"))
            for v in merged_videos
        ):
            break

    # Keep any remaining metadata-only or DRM entries for transparent display.
    for v in program.get("video") or []:
        key = (v.get("bid"), v.get("ff"), v.get("vid"))
        if key not in seen_keys:
            seen_keys.add(key)
            merged_videos.append(v)

    program["video"] = merged_videos
    print(
        Fore.GREEN
        + f"\nDash resolved -> {len(merged_videos)} video entries, "
        + f"{len(program.get('stl') or [])} subtitles (Time: {elapsed_ms} ms)"
        + Style.RESET_ALL
    )
    return dash_json, suggested_name, iq_ctx


def fetch_dash_json(
    dash_input: str, cookie_file: Optional[Path] = None
) -> dict[str, Any]:
    """Load DASH JSON either from a local file path or an HTTP(S) dash URL."""
    candidate = Path(dash_input)
    if candidate.is_file():
        print(Fore.CYAN + f"Loading local dash JSON: {candidate}" + Style.RESET_ALL)
        with candidate.open("r", encoding="utf-8") as fh:
            return json.load(fh)

    headers = dict(DEFAULT_HEADERS)
    if "iqiyi.com" in dash_input:
        headers["Origin"] = "https://www.iqiyi.com"

    cookies = None
    if cookie_file and cookie_file.is_file():
        cookies = load_netscape_cookies(cookie_file)
        print(
            Fore.CYAN
            + f"Using cookies from: {cookie_file.name} ({len(cookies)} entries)"
            + Style.RESET_ALL
        )

    start_time = time.time()
    resp = requests.get(dash_input, headers=headers, cookies=cookies, timeout=20)
    elapsed_ms = int((time.time() - start_time) * 1000)
    _log_dash_response(resp, elapsed_ms)
    resp.raise_for_status()
    return resp.json()


def inspect_m3u8_drm(m3u8_text: str) -> tuple[bool, str]:
    """Check inline M3U8 text for DRM encryption methods (non-DRM excludes SAMPLE-AES/DRM keys)."""
    if not m3u8_text:
        return False, ""
    for line in m3u8_text.splitlines():
        if line.startswith("#EXT-X-KEY"):
            upper = line.upper()
            if (
                "SAMPLE-AES" in upper
                or "SKD://" in upper
                or "WIDEVINE" in upper
                or "PLAYREADY" in upper
                or "KEYFORMAT" in upper
            ):
                return True, "m3u8-key-drm"
    return False, ""


def infer_resolution(scrsz: Optional[str], bid: int) -> tuple[str, int]:
    """Infer display resolution label and numeric ranking score from scrsz and bid."""
    if scrsz and "x" in scrsz.lower():
        parts = scrsz.lower().split("x", 1)
        try:
            width = int(parts[0])
            height = int(parts[1])
            if width >= 3800 or height >= 2000:
                return f"2160p ({scrsz})", max(bid, 800)
            if width >= 2500 or height >= 1400:
                return f"1440p ({scrsz})", max(bid, 700)
            if width >= 1900 or height >= 1000:
                return f"1080p ({scrsz})", max(bid, 600)
            if width >= 1200 or height >= 700:
                return f"720p ({scrsz})", max(bid, 500)
            return f"{height}p ({scrsz})", max(bid, height)
        except ValueError:
            pass

    if bid in BID_LABELS:
        return BID_LABELS[bid]
    return f"bid={bid}", bid


def detect_manifest(
    entry: dict[str, Any], base_dm3u8: str = "https://cache-m.iq.com/dc/dt/"
) -> tuple[str, str]:
    """Identify the downloadable manifest type and payload from a stream entry."""
    m3u8_inline = entry.get("m3u8")
    if isinstance(m3u8_inline, str) and m3u8_inline.strip():
        return "m3u8-inline", m3u8_inline
    m3u8_url = entry.get("m3u8Url")
    if isinstance(m3u8_url, str) and m3u8_url.strip():
        return "m3u8-url", urljoin(base_dm3u8, m3u8_url.strip())
    mpd_url = entry.get("mpdUrl")
    if isinstance(mpd_url, str) and mpd_url.strip():
        return "mpd-url", urljoin(base_dm3u8, mpd_url.strip())
    if entry.get("fs"):
        return "fs-only", ""
    return "none", ""


def parse_video_tracks(
    program: dict[str, Any], base_dm3u8: str = "https://cache-m.iq.com/dc/dt/"
) -> list[TrackInfo]:
    """Parse all video entries from dash program data and flag DRM vs non-DRM."""
    tracks: list[TrackInfo] = []
    for idx, v in enumerate(program.get("video", []) or []):
        bid = int(v.get("bid") or 0)
        scrsz = v.get("scrsz")
        res_label, res_score = infer_resolution(scrsz, bid)

        ff = str(v.get("ff") or "")
        ff_lower = ff.lower()
        is_hevc = "265" in ff_lower or "hevc" in ff_lower or "hvc" in ff_lower
        codec_label = f"HEVC ({ff})" if is_hevc else (f"H.264 ({ff})" if ff else "unknown")

        source_type, payload = detect_manifest(v, base_dm3u8=base_dm3u8)

        drm_reason = ""
        is_drm = False
        if v.get("drm"):
            is_drm = True
            drm_reason = f"drmType={v.get('drmType')}"
        elif v.get("isdrm"):
            is_drm = True
            drm_reason = "isdrm=1"
        elif source_type == "m3u8-inline":
            m3u8_drm, m3u8_reason = inspect_m3u8_drm(payload)
            if m3u8_drm:
                is_drm = True
                drm_reason = m3u8_reason

        tracks.append(
            TrackInfo(
                index=idx,
                kind="video",
                bid=bid,
                res_label=res_label,
                res_score=res_score,
                codec_label=codec_label,
                is_hevc=is_hevc,
                size_bytes=int(v.get("vsize") or 0),
                fps=int(v.get("fr") or 0),
                name=str(v.get("name") or ""),
                lid=v.get("lid"),
                is_drm=is_drm,
                drm_reason=drm_reason,
                source_type=source_type,
                payload=payload,
                raw=v,
            )
        )
    return tracks


def parse_audio_tracks(
    program: dict[str, Any], allow_iq_lid_amp4: bool = False
) -> list[TrackInfo]:
    """Parse all separate audio entries from dash program data."""
    tracks: list[TrackInfo] = []
    for idx, a in enumerate(program.get("audio", []) or []):
        bid = int(a.get("bid") or 0)
        cf = str(a.get("cf") or "audio")
        ff = str(a.get("ff") or "")
        source_type, payload = detect_manifest(a)

        is_drm = bool(a.get("drm") or a.get("isdrm"))
        drm_reason = "drm" if is_drm else ""
        if not is_drm and source_type == "m3u8-inline":
            m3u8_drm, m3u8_reason = inspect_m3u8_drm(payload)
            if m3u8_drm:
                is_drm = True
                drm_reason = m3u8_reason

        if (
            not is_drm
            and allow_iq_lid_amp4
            and source_type in {"fs-only", "none"}
            and a.get("lid") is not None
        ):
            source_type = "iq-lid-amp4"

        tracks.append(
            TrackInfo(
                index=idx,
                kind="audio",
                bid=bid,
                res_label=f"bid={bid}",
                res_score=bid,
                codec_label=f"{cf}/{ff}" if ff else cf,
                is_hevc=False,
                size_bytes=int(a.get("asize") or 0),
                fps=0,
                name=str(a.get("name") or f"Audio {idx}"),
                lid=a.get("lid"),
                is_drm=is_drm,
                drm_reason=drm_reason,
                source_type=source_type,
                payload=payload,
                raw=a,
            )
        )
    return tracks


def is_downloadable_nondrm(track: TrackInfo) -> bool:
    """Return True only if track is strictly non-DRM and exposes a downloadable source."""
    return (not track.is_drm) and track.source_type in {
        "m3u8-inline",
        "m3u8-url",
        "mpd-url",
        "iq-lid-amp4",
    }


def pick_best_video_track(
    tracks: list[TrackInfo], prefer_hevc: bool = True
) -> Optional[TrackInfo]:
    """Select the highest-resolution non-DRM video track (preferring 2160p & HEVC)."""
    candidates = [t for t in tracks if is_downloadable_nondrm(t)]
    if not candidates:
        return None
    return max(
        candidates,
        key=lambda t: (
            t.res_score,
            1 if (t.is_hevc == prefer_hevc) else 0,
            t.size_bytes,
            t.fps,
        ),
    )


def print_tracks_table(
    video_tracks: list[TrackInfo],
    audio_tracks: list[TrackInfo],
    best_video: Optional[TrackInfo],
) -> None:
    """Display parsed video and audio tracks with DRM and manifest status."""
    print("\n=== VIDEO TRACKS ===")
    if not video_tracks:
        print("  (Tidak ada track video)")
    for t in video_tracks:
        drm_tag = (
            Fore.RED + f"DRM ({t.drm_reason})" + Style.RESET_ALL
            if t.is_drm
            else Fore.GREEN + "NON-DRM" + Style.RESET_ALL
        )
        src_tag = (
            Fore.CYAN + t.source_type + Style.RESET_ALL
            if is_downloadable_nondrm(t)
            else Fore.YELLOW + t.source_type + Style.RESET_ALL
        )
        star = Fore.GREEN + " [AUTO BEST]" + Style.RESET_ALL if (best_video and t.index == best_video.index) else ""
        print(
            f"  [{t.index:2d}] {t.res_label:<18} | {t.codec_label:<14} | "
            f"{format_bytes(t.size_bytes):<10} | {t.fps:>2}fps | {t.name or '-':<6} | "
            f"{drm_tag} | {src_tag}{star}"
        )

    print("\n=== AUDIO TRACKS ===")
    if not audio_tracks:
        print("  (Tidak ada track audio terpisah; audio biasanya menyatu di stream video)")
    for a in audio_tracks:
        drm_tag = (
            Fore.RED + f"DRM ({a.drm_reason})" + Style.RESET_ALL
            if a.is_drm
            else Fore.GREEN + "NON-DRM" + Style.RESET_ALL
        )
        src_tag = (
            Fore.CYAN + a.source_type + Style.RESET_ALL
            if is_downloadable_nondrm(a)
            else Fore.YELLOW + a.source_type + Style.RESET_ALL
        )
        print(
            f"  [{a.index:2d}] {a.name:<10} | {a.codec_label:<12} | bid={a.bid:<4} | "
            f"{format_bytes(a.size_bytes):<10} | lid={a.lid} | {drm_tag} | {src_tag}"
        )


def infer_audio_language(name: str, lid: Any = None) -> tuple[str, str]:
    """Map an iQIYI audio track lid/name to (lang_code, display_name)."""
    if lid is not None and str(lid) in AUDIO_LID_MAP:
        return AUDIO_LID_MAP[str(lid)]
    cleaned = name.strip()
    lower = cleaned.lower()
    if cleaned in AUDIO_NAME_LANG_MAP:
        return AUDIO_NAME_LANG_MAP[cleaned]
    if lower in AUDIO_NAME_LANG_MAP:
        return AUDIO_NAME_LANG_MAP[lower]
    return "und", cleaned or "Audio"


def infer_subtitle_language(sub_path: Path) -> tuple[str, str]:
    """Infer Matroska language tag and display name from Subtitle-Downloader filename/parent."""
    stem_parts = sub_path.stem.lower().split(".")
    parent_lower = sub_path.parent.name.lower()

    candidates = []
    if stem_parts:
        candidates.append(stem_parts[-1])
    candidates.append(parent_lower)

    for cand in candidates:
        if cand in SUBTITLE_LANG_MAP:
            return SUBTITLE_LANG_MAP[cand]
    return "und", sub_path.parent.name or "Unknown"


def matches_episode_tag(path: Path, episode_tag: str) -> bool:
    """Match an episode token (e.g. E01 or S01E01) without false-matching E010."""
    tag = episode_tag.strip()
    if not tag:
        return True
    left = r"(?<!\d)" if tag[0].isdigit() else r"(?<![A-Za-z])"
    right = r"(?!\d)" if tag[-1].isdigit() else r"(?![A-Za-z0-9])"
    pattern = re.compile(left + re.escape(tag) + right, re.IGNORECASE)
    return bool(pattern.search(path.name))


def collect_subtitles(
    sub_dir: Optional[Path] = None,
    sub_files: Optional[list[Path]] = None,
    episode_tag: Optional[str] = None,
) -> list[Path]:
    """Collect subtitle files from a Subtitle-Downloader folder and/or explicit files."""
    found: list[Path] = []
    if sub_dir:
        if not sub_dir.exists():
            raise FileNotFoundError(f"Subtitle directory not found: {sub_dir}")
        for path in sorted(sub_dir.rglob("*")):
            if path.is_file() and path.suffix.lower() in SUBTITLE_EXTENSIONS:
                if episode_tag and not matches_episode_tag(path, episode_tag):
                    continue
                found.append(path)

    for f in sub_files or []:
        if not f.is_file():
            raise FileNotFoundError(f"Subtitle file not found: {f}")
        found.append(f)

    # Deduplicate while preserving deterministic sort order by inferred language + name.
    unique = list(dict.fromkeys(found))
    unique.sort(key=lambda p: (infer_subtitle_language(p)[0], p.name.lower()))
    return unique


def prepare_re_input(
    track: TrackInfo, temp_dir: Path, stem: str
) -> tuple[str, Optional[Path]]:
    """Return input argument for N_m3u8DL-RE and optional temp manifest path."""
    if track.source_type == "m3u8-inline":
        temp_dir.mkdir(parents=True, exist_ok=True)
        manifest_path = temp_dir / f"{stem}.m3u8"
        manifest_path.write_text(track.payload, encoding="utf-8")
        return str(manifest_path), manifest_path
    return track.payload, None


def find_output_media(save_dir: Path, save_name: str) -> Optional[Path]:
    """Locate the downloaded/muxed file produced by N_m3u8DL-RE."""
    for ext in (".mkv", ".mp4", ".ts", ".m4a", ".aac"):
        exact = save_dir / f"{save_name}{ext}"
        if exact.is_file():
            return exact
    matches = sorted(
        save_dir.glob(f"{save_name}*"),
        key=lambda p: p.stat().st_mtime,
        reverse=True,
    )
    for m in matches:
        if m.is_file() and m.suffix.lower() not in {".m3u8", ".mpd", ".json", ".txt"}:
            return m
    return None


def run_n_m3u8dl_re(
    paths: dict[str, str],
    input_arg: str,
    save_dir: Path,
    save_name: str,
    tmp_dir: Optional[Path] = None,
    mux_mkv: bool = True,
    select_video: Optional[str] = None,
    select_audio: Optional[str] = None,
    extra_args: Optional[list[str]] = None,
) -> Path:
    """Invoke N_m3u8DL-RE v0.6.0 with configured ffmpeg, mkvmerge, and safe tmp_dir."""
    re_exe = resolve_binary(paths["n_m3u8dl_re"], ("N_m3u8DL-RE.exe", "N_m3u8DL-RE"))
    if not re_exe:
        raise FileNotFoundError(
            f"N_m3u8DL-RE tidak ditemukan di '{paths['n_m3u8dl_re']}' maupun di PATH."
        )

    save_dir.mkdir(parents=True, exist_ok=True)
    work_tmp = tmp_dir or (save_dir / f"{save_name}.__tmp")
    work_tmp.mkdir(parents=True, exist_ok=True)

    cmd = [
        str(re_exe),
        input_arg,
        "--tmp-dir",
        str(work_tmp),
        "--save-dir",
        str(save_dir),
        "--save-name",
        save_name,
        "--auto-select",
        "--concurrent-download",
    ]

    ffmpeg_exe = resolve_binary(paths["ffmpeg"], ("ffmpeg.exe", "ffmpeg"))
    if ffmpeg_exe:
        cmd.extend(["--ffmpeg-binary-path", str(ffmpeg_exe)])

    if select_video:
        cmd.extend(["-sv", select_video])
    if select_audio:
        cmd.extend(["-sa", select_audio])

    if mux_mkv:
        mkvmerge_exe = resolve_binary(paths["mkvmerge"], ("mkvmerge.exe", "mkvmerge"))
        if mkvmerge_exe:
            escaped_bin = str(mkvmerge_exe).replace(":", "\\:")
            cmd.extend(["-M", f"format=mkv:muxer=mkvmerge:bin_path={escaped_bin}"])
        else:
            cmd.extend(["-M", "format=mkv:muxer=mkvmerge"])

    if extra_args:
        cmd.extend(extra_args)

    print(Fore.CYAN + "\nRunning N_m3u8DL-RE:" + Style.RESET_ALL)
    print(" ", format_cmd(cmd))
    result = subprocess.run(cmd, cwd=str(save_dir), check=False)
    if result.returncode != 0:
        raise RuntimeError(f"N_m3u8DL-RE gagal dengan exit code {result.returncode}")

    out_file = find_output_media(save_dir, save_name)
    if not out_file:
        raise FileNotFoundError(
            f"File hasil unduhan N_m3u8DL-RE tidak ditemukan untuk prefix '{save_name}' di {save_dir}"
        )
    return out_file


def build_mkvmerge_command(
    mkvmerge_exe: Path,
    output_mkv: Path,
    video_file: Path,
    extra_audio_files: list[tuple[Path, str, str]],
    subtitles: list[Path],
    default_sub_lang: str = "id",
) -> list[str]:
    """Build a mkvmerge command combining video, extra audio tracks, and multi-subs."""
    cmd = [str(mkvmerge_exe), "-o", str(output_mkv), str(video_file)]

    for audio_path, lang_code, track_name in extra_audio_files:
        cmd.extend(
            [
                "--language",
                f"0:{lang_code}",
                "--track-name",
                f"0:{track_name}",
                "--default-track-flag",
                "0:no",
                str(audio_path),
            ]
        )

    default_assigned = False
    pref_norm = default_sub_lang.lower()
    # Check if preferred default exists among collected subtitles.
    has_preferred = any(
        infer_subtitle_language(s)[0].lower() == pref_norm for s in subtitles
    )

    for sub_path in subtitles:
        lang_code, track_name = infer_subtitle_language(sub_path)
        if has_preferred:
            is_default = (lang_code.lower() == pref_norm) and not default_assigned
        else:
            is_default = not default_assigned
        if is_default:
            default_assigned = True

        cmd.extend(
            [
                "--language",
                f"0:{lang_code}",
                "--track-name",
                f"0:{track_name}",
                "--default-track-flag",
                f"0:{'yes' if is_default else 'no'}",
                str(sub_path),
            ]
        )

    return cmd


def run_mkvmerge(cmd: list[str]) -> None:
    """Print and execute mkvmerge command."""
    print(Fore.CYAN + "\nRunning mkvmerge:" + Style.RESET_ALL)
    print(" ", format_cmd(cmd))
    result = subprocess.run(cmd, check=False)
    # mkvmerge returns 0 on success, 1 on warnings (still produces output), 2 on fatal error.
    if result.returncode not in (0, 1):
        raise RuntimeError(f"mkvmerge gagal dengan exit code {result.returncode}")


def parse_args() -> argparse.Namespace:
    """Define CLI arguments."""
    parser = argparse.ArgumentParser(
        description=(
            "iQIYI-Downloader CLI: pilih track non-DRM tertinggi (2160p/HEVC/audio) "
            "via N_m3u8DL-RE v0.6.0 dan mux multi-sub Subtitle-Downloader ke .mkv."
        )
    )
    parser.add_argument(
        "-u",
        "--dash",
        help="URL halaman iq.com/play/..., URL dash (cache.video.iqiyi.com), atau path file JSON dash lokal",
    )
    parser.add_argument("-n", "--name", help="Nama output (tanpa ekstensi)")
    parser.add_argument("-o", "--output", help="Folder output (default dari paths.json)")
    parser.add_argument("--config", help="Path file paths.json custom")
    parser.add_argument("--cookies", help="Path Netscape cookies.txt (opsional)")
    parser.add_argument(
        "--list-tracks",
        action="store_true",
        help="Tampilkan daftar track video & audio dari JSON dash lalu keluar",
    )
    parser.add_argument(
        "--select-index",
        type=int,
        help="Index track video non-DRM yang dipilih (default: auto terbaik)",
    )
    parser.add_argument(
        "--audio-index",
        help="Index track audio terpisah non-DRM (mis. '0', '0,1', 'all', atau 'none')",
    )
    parser.add_argument(
        "--no-hevc",
        action="store_true",
        help="Jangan prioritaskan HEVC (265ts) saat auto-select",
    )
    parser.add_argument("-sv", "--select-video", help="Filter -sv tambahan diteruskan ke N_m3u8DL-RE")
    parser.add_argument("-sa", "--select-audio", help="Filter -sa tambahan diteruskan ke N_m3u8DL-RE")
    parser.add_argument(
        "--sub-dir",
        help="Folder subtitle hasil Subtitle-Downloader untuk digabung via mkvmerge",
    )
    parser.add_argument(
        "--sub-file",
        action="append",
        help="File subtitle tambahan (.srt/.ass/.vtt); bisa dipakai berulang",
    )
    parser.add_argument(
        "-e",
        "--episode-tag",
        help="Filter episode saat scan --sub-dir (mis. E01 atau S01E01)",
    )
    parser.add_argument(
        "--default-sub",
        default="id",
        help="Kode bahasa subtitle default di MKV (default: id)",
    )
    parser.add_argument(
        "--mux-subs-only",
        action="store_true",
        help="Langsung mux video yang sudah ada + multi-sub ke .mkv tanpa download ulang",
    )
    parser.add_argument(
        "--video",
        help="Path file video existing untuk mode --mux-subs-only",
    )
    parser.add_argument(
        "--auto-stl",
        action="store_true",
        help="Otomatis unduh multi-subtitle dari field program.stl di JSON dash bila --sub-dir tidak diberikan",
    )
    parser.add_argument(
        "--no-dialog",
        action="store_true",
        help="Nonaktifkan dialog Save File bawaan Windows dan gunakan prompt teks / default path",
    )
    parser.add_argument(
        "--keep-temp",
        action="store_true",
        help="Simpan file sementara (.m3u8 dan file video/audio pra-mux)",
    )
    return parser.parse_args()


def handle_mux_only(args: argparse.Namespace, paths: dict[str, str]) -> int:
    """Mux an existing video file with Subtitle-Downloader multi-subs using mkvmerge."""
    video_input = args.video or input("\nPath file video (.mp4/.mkv): ").strip().strip('"')
    video_path = Path(video_input)
    if not video_path.is_file():
        print(Fore.RED + f"File video tidak ditemukan: {video_path}" + Style.RESET_ALL)
        return 1

    sub_dir_input = args.sub_dir or input(
        "Path folder subtitle (Subtitle-Downloader downloads\\...): "
    ).strip().strip('"')
    sub_dir = Path(sub_dir_input) if sub_dir_input else None
    sub_files = [Path(p) for p in (args.sub_file or [])]

    subtitles = collect_subtitles(
        sub_dir=sub_dir, sub_files=sub_files, episode_tag=args.episode_tag
    )
    if not subtitles:
        print(Fore.RED + "Tidak ada file subtitle yang cocok ditemukan." + Style.RESET_ALL)
        return 1

    print(Fore.GREEN + f"\nDitemukan {len(subtitles)} subtitle:" + Style.RESET_ALL)
    for s in subtitles:
        lang_code, track_name = infer_subtitle_language(s)
        print(f"  - [{lang_code}] {track_name}: {s}")

    out_dir = Path(args.output) if args.output else video_path.parent
    out_dir.mkdir(parents=True, exist_ok=True)
    out_name = args.name or f"{video_path.stem}.multisub"
    output_mkv = out_dir / (out_name if out_name.lower().endswith(".mkv") else f"{out_name}.mkv")

    mkvmerge_exe = resolve_binary(paths["mkvmerge"], ("mkvmerge.exe", "mkvmerge"))
    if not mkvmerge_exe:
        print(Fore.RED + f"mkvmerge tidak ditemukan di '{paths['mkvmerge']}' maupun PATH." + Style.RESET_ALL)
        return 1

    cmd = build_mkvmerge_command(
        mkvmerge_exe=mkvmerge_exe,
        output_mkv=output_mkv,
        video_file=video_path,
        extra_audio_files=[],
        subtitles=subtitles,
        default_sub_lang=args.default_sub,
    )
    run_mkvmerge(cmd)
    print(Fore.GREEN + f"\nSelesai mux MKV: {output_mkv}" + Style.RESET_ALL)
    return 0


def choose_output_path_dialog(
    initial_dir: Path, suggested_filename: str
) -> Optional[Path]:
    """Open native Windows Save File dialog so user can choose folder and filename."""
    try:
        import tkinter as tk
        from tkinter import filedialog

        initial_dir.mkdir(parents=True, exist_ok=True)
        default_name = (
            suggested_filename
            if suggested_filename.lower().endswith(".mkv")
            else f"{suggested_filename}.mkv"
        )
        root = tk.Tk()
        try:
            root.withdraw()
            root.attributes("-topmost", True)
            root.update()
            chosen = filedialog.asksaveasfilename(
                parent=root,
                title="Simpan Video MKV iQIYI",
                initialdir=str(initial_dir),
                initialfile=default_name,
                defaultextension=".mkv",
                filetypes=[("Matroska Video (*.mkv)", "*.mkv"), ("All Files (*.*)", "*.*")],
            )
        finally:
            root.destroy()
    except Exception:
        return None

    return Path(chosen) if chosen else None


def download_iq_fs_audio(
    audio_track: TrackInfo,
    iq_ctx: dict[str, Any],
    paths: dict[str, str],
    work_dir: Path,
    save_name: str,
    video_bid: int,
) -> Path:
    """Download an iq.com separate audio dub track (gzip-header + amp4 chunks) to .m4a."""
    session: requests.Session = iq_ctx["session"]
    fs_list = audio_track.raw.get("fs")
    dd_base = iq_ctx["dd"]

    if not fs_list:
        bid_str = str(video_bid or audio_track.bid or "600")
        dash_json, _ = _request_iq_dash(
            session=session,
            cmd5x_js=iq_ctx["cmd5x_js"],
            node_exe=iq_ctx["node_exe"],
            tvid=iq_ctx["tvid"],
            vid=iq_ctx["vid"],
            bid=bid_str,
            ptid=iq_ctx["ptid"],
            uid=iq_ctx["uid"],
            qc005=iq_ctx["qc005"],
            dfp=iq_ctx["dfp"],
            mode=iq_ctx["mode"],
            lang=iq_ctx["lang"],
            ut_list=iq_ctx["ut_list"],
            prefer_hevc=iq_ctx["prefer_hevc"],
            lid=str(audio_track.lid),
        )
        data_obj = dash_json.get("data") or {}
        dd_base = str(data_obj.get("dd") or dd_base)
        audios = (data_obj.get("program") or {}).get("audio") or []
        matched = next(
            (a for a in audios if str(a.get("lid")) == str(audio_track.lid) and a.get("fs")),
            None,
        )
        if not matched:
            raise RuntimeError(
                f"Segmen audio fs tidak tersedia untuk {audio_track.name} (lid={audio_track.lid})."
            )
        fs_list = matched["fs"]

    work_dir.mkdir(parents=True, exist_ok=True)
    raw_mp4 = work_dir / f"{save_name}.raw.mp4"
    print(
        Fore.CYAN
        + f"\nDownloading audio dub: {audio_track.name} (lid={audio_track.lid}, {len(fs_list)} segmen)..."
        + Style.RESET_ALL
    )
    with raw_mp4.open("wb") as out_fh:
        for idx, seg in enumerate(fs_list):
            rel = seg.get("l")
            if not rel:
                raise RuntimeError(f"Segmen audio ke-{idx} tidak memiliki path 'l'.")
            meta_resp = session.get(dd_base + rel, timeout=20)
            meta_resp.raise_for_status()
            cdn_url = meta_resp.json().get("l")
            if not cdn_url:
                raise RuntimeError(f"CDN URL audio tidak ditemukan untuk segmen {idx}.")
            seg_resp = session.get(cdn_url, timeout=60)
            seg_resp.raise_for_status()
            chunk = seg_resp.content
            if idx == 0 and chunk.startswith(b"\x1f\x8b"):
                chunk = gzip.decompress(chunk)
            out_fh.write(chunk)

    ffmpeg_exe = resolve_binary(paths["ffmpeg"], ("ffmpeg.exe", "ffmpeg"))
    if not ffmpeg_exe:
        return raw_mp4

    out_m4a = work_dir / f"{save_name}.m4a"
    res = subprocess.run(
        [str(ffmpeg_exe), "-y", "-i", str(raw_mp4), "-vn", "-c:a", "copy", str(out_m4a)],
        capture_output=True,
        text=True,
        check=False,
    )
    if res.returncode != 0 or not out_m4a.is_file():
        raise RuntimeError(f"FFmpeg gagal mengonversi audio {audio_track.name}: {res.stderr[-300:]}")
    raw_mp4.unlink(missing_ok=True)
    return out_m4a


def select_audio_indices(
    audio_tracks: list[TrackInfo],
    audio_arg: Optional[str],
    interactive: bool,
    embedded_video_lid: Any = None,
) -> list[TrackInfo]:
    """Select downloadable non-DRM separate audio tracks (avoiding duplicate embedded dub)."""
    downloadable = [a for a in audio_tracks if is_downloadable_nondrm(a)]
    if not downloadable:
        return []

    def _dedupe_extra(tracks: list[TrackInfo], skip_embedded: bool) -> list[TrackInfo]:
        picked: list[TrackInfo] = []
        seen_lids: set[str] = set()
        for t in sorted(tracks, key=lambda x: x.bid, reverse=True):
            lid_str = str(t.lid)
            if skip_embedded and embedded_video_lid is not None and lid_str == str(embedded_video_lid):
                continue
            if lid_str in seen_lids:
                continue
            seen_lids.add(lid_str)
            picked.append(t)
        return picked

    if audio_arg:
        token = audio_arg.strip().lower()
        if token == "none":
            return []
        if token == "all":
            return _dedupe_extra(downloadable, skip_embedded=True)
        picked: list[TrackInfo] = []
        for raw_idx in token.split(","):
            idx = int(raw_idx.strip())
            match = next((a for a in downloadable if a.index == idx), None)
            if not match:
                raise ValueError(
                    f"Audio index {idx} tidak tersedia atau ber-DRM / tanpa manifest."
                )
            picked.append(match)
        return picked

    if not interactive:
        return []

    extras = _dedupe_extra(downloadable, skip_embedded=True)
    if extras:
        extra_desc = ", ".join(f"[{a.index}] {a.name}" for a in extras)
        prompt = (
            f"\nAudio tambahan non-DRM tersedia ({extra_desc}). "
            "Pilih index (mis. 1,3 / all / Enter=pakai audio bawaan video saja): "
        )
    else:
        prompt = "\nAudio terpisah non-DRM tersedia. Pilih index (mis. 0,1 / all / Enter=skip): "

    choice = input(prompt).strip()
    if not choice:
        return []
    return select_audio_indices(
        audio_tracks, choice, interactive=False, embedded_video_lid=embedded_video_lid
    )


def download_stl_subtitles(
    program: dict[str, Any],
    out_dir: Path,
    base_name: str,
    dstl: str = "https://meta.video.iqiyi.com",
) -> list[Path]:
    """Download non-empty multi-subtitles listed in dash data.program.stl."""
    stl_list = program.get("stl") or []
    if not stl_list:
        return []
    sub_dir = out_dir / f"{base_name}.__subs"
    sub_dir.mkdir(parents=True, exist_ok=True)
    base_dstl = dstl or "https://meta.video.iqiyi.com"
    downloaded: list[Path] = []
    for item in stl_list:
        lid_key = str(item.get("lid") or "")
        if lid_key in LID_SUB_MAP:
            lang_code, _ = LID_SUB_MAP[lid_key]
        else:
            raw_lang = str(item.get("_name") or "und").strip().lower()
            lang_code, _ = SUBTITLE_LANG_MAP.get(raw_lang, ("und", raw_lang))

        rel_path = item.get("srt") or item.get("webvtt")
        if not rel_path:
            continue
        sub_url = urljoin(base_dstl.rstrip("/") + "/", str(rel_path).replace("\\/", "/").lstrip("/"))
        ext = ".srt" if item.get("srt") else ".vtt"
        target = sub_dir / f"{base_name}.{lang_code}{ext}"
        resp = requests.get(
            sub_url, headers={"User-Agent": DEFAULT_HEADERS["User-Agent"]}, timeout=15
        )
        if resp.ok and resp.content:
            target.write_bytes(resp.content)
            downloaded.append(target)
    return downloaded


def run_once(args: argparse.Namespace, paths: dict[str, str]) -> int:
    """Execute a single download or mux operation."""
    if args.mux_subs_only:
        return handle_mux_only(args, paths)

    interactive = not bool(args.dash)
    dash_input = args.dash or input(
        "\nURL iq.com/play/..., dash link, atau path JSON dash: "
    ).strip().strip('"')
    if not dash_input:
        print(Fore.RED + "Input URL/dash kosong." + Style.RESET_ALL)
        return 1

    cookie_path: Optional[Path] = Path(args.cookies) if args.cookies else None
    if not cookie_path:
        default_cookie = Path(paths["subtitle_cookies_file"])
        if default_cookie.is_file():
            cookie_path = default_cookie

    suggested_name = ""
    iq_ctx: Optional[dict[str, Any]] = None
    prefer_hevc = not args.no_hevc
    try:
        if "iq.com/play/" in dash_input:
            dash_json, suggested_name, iq_ctx = resolve_iq_play_url(
                dash_input,
                paths=paths,
                cookie_file=cookie_path,
                prefer_hevc=prefer_hevc,
                fetch_all_bids=bool(args.list_tracks or interactive),
            )
        else:
            dash_json = fetch_dash_json(dash_input, cookie_file=cookie_path)
    except Exception as exc:
        print(Fore.RED + f"Gagal mengambil/membaca JSON dash: {exc}" + Style.RESET_ALL)
        return 1

    data_obj = dash_json.get("data") or {}
    program = data_obj.get("program")
    if not isinstance(program, dict):
        boss_ts = data_obj.get("boss_ts") or {}
        if boss_ts:
            print(
                Fore.RED
                + f"iQIYI menolak permintaan dash -> code={boss_ts.get('code')} | msg={boss_ts.get('msg')}"
                + Style.RESET_ALL
            )
            print(
                Fore.YELLOW
                + f"Solusi: ekspor cookies akun iq.com Anda ke '{paths['subtitle_cookies_file']}' "
                + "(wajib berisi '__dfp' & sesi login) atau tempel URL 'cache-video.iq.com/dash?...' langsung dari DevTools F12."
                + Style.RESET_ALL
            )
        else:
            print(Fore.RED + "Struktur JSON dash tidak memiliki data.program." + Style.RESET_ALL)
        return 1

    base_dm3u8 = str(data_obj.get("dm3u8") or "https://cache-m.iq.com/dc/dt/")
    video_tracks = parse_video_tracks(program, base_dm3u8=base_dm3u8)
    audio_tracks = parse_audio_tracks(program, allow_iq_lid_amp4=bool(iq_ctx))
    best_video = pick_best_video_track(video_tracks, prefer_hevc=prefer_hevc)

    print_tracks_table(video_tracks, audio_tracks, best_video)

    if args.list_tracks:
        return 0

    if args.select_index is not None:
        selected_video = next((t for t in video_tracks if t.index == args.select_index), None)
        if not selected_video:
            print(Fore.RED + f"Video index {args.select_index} tidak ditemukan." + Style.RESET_ALL)
            return 1
        if not is_downloadable_nondrm(selected_video):
            print(
                Fore.RED
                + f"Track [{selected_video.index}] ditolak: DRM={selected_video.is_drm}, "
                f"source={selected_video.source_type}."
                + Style.RESET_ALL
            )
            return 1
    else:
        if interactive and any(is_downloadable_nondrm(t) for t in video_tracks):
            prompt = (
                f"\nPilih index video non-DRM [Enter = Auto ({best_video.index}: "
                f"{best_video.res_label} {best_video.codec_label})]: "
            )
            raw_choice = input(prompt).strip()
            if raw_choice:
                idx = int(raw_choice)
                selected_video = next((t for t in video_tracks if t.index == idx), None)
                if not selected_video or not is_downloadable_nondrm(selected_video):
                    print(
                        Fore.RED
                        + "Index tidak valid, ber-DRM, atau tidak memiliki manifest m3u8/mpd."
                        + Style.RESET_ALL
                    )
                    return 1
            else:
                selected_video = best_video
        else:
            selected_video = best_video

    if not selected_video:
        print(
            Fore.RED
            + "\nTidak ada track video non-DRM dengan manifest m3u8/mpd yang bisa diunduh."
            + Style.RESET_ALL
        )
        return 1

    selected_audios = select_audio_indices(
        audio_tracks,
        args.audio_index,
        interactive=interactive,
        embedded_video_lid=selected_video.lid,
    )

    default_dir = Path(args.output) if args.output else Path(paths["output_dir"])
    default_stem = (args.name or suggested_name or "iqiyi_output")
    if default_stem.lower().endswith(".mkv"):
        default_stem = default_stem[:-4]

    if args.output and args.name:
        save_dir = Path(args.output)
        output_stem = default_stem
    elif interactive and not args.no_dialog and not (args.output or args.name):
        print(Fore.CYAN + "\nMembuka dialog Save As Windows untuk memilih lokasi & nama file..." + Style.RESET_ALL)
        chosen_path = choose_output_path_dialog(default_dir, f"{default_stem}.mkv")
        if chosen_path is None:
            fallback = input(
                f"\nDialog dibatalkan / tidak tersedia. Output name [Enter = {default_stem}, ketik 'q' batal]: "
            ).strip()
            if fallback.lower() == "q":
                print("Dibatalkan.")
                return 0
            raw_name = fallback or default_stem
            chosen_path = Path(raw_name) if os.path.isabs(raw_name) else (default_dir / raw_name)
        save_dir = chosen_path.parent
        output_stem = chosen_path.stem if chosen_path.suffix.lower() == ".mkv" else chosen_path.name
    else:
        save_dir = default_dir
        if args.name:
            output_stem = default_stem
        else:
            prompt_suffix = f" [Enter = {default_stem}]" if default_stem else ""
            raw_name = input(f"\nOutput name{prompt_suffix}: ").strip() or default_stem
            output_stem = raw_name[:-4] if raw_name.lower().endswith(".mkv") else raw_name

    if not output_stem:
        print(Fore.RED + "Nama output wajib diisi." + Style.RESET_ALL)
        return 1

    save_dir.mkdir(parents=True, exist_ok=True)
    tmp_work_dir = save_dir / f"{output_stem}.__tmp"

    sub_dir_val = args.sub_dir
    if interactive and not sub_dir_val and not args.sub_file:
        sub_dir_val = input(
            "Folder multi-sub dari Subtitle-Downloader (Enter jika skip / pakai stl): "
        ).strip().strip('"')

    ep_tag = args.episode_tag
    if interactive and sub_dir_val and not ep_tag:
        ep_tag = input(
            "Filter episode untuk multi-sub (mis. E01, Enter jika semua di folder): "
        ).strip() or None

    subtitles = collect_subtitles(
        sub_dir=Path(sub_dir_val) if sub_dir_val else None,
        sub_files=[Path(p) for p in (args.sub_file or [])],
        episode_tag=ep_tag,
    )

    temp_files: list[Path] = []
    if not subtitles and (args.auto_stl or "iq.com/play/" in dash_input) and program.get("stl"):
        stl_subs = download_stl_subtitles(
            program,
            save_dir,
            output_stem,
            dstl=str(data_obj.get("dstl") or "https://meta.video.iqiyi.com"),
        )
        if stl_subs:
            print(Fore.GREEN + f"Mengunduh {len(stl_subs)} multi-sub dari program.stl." + Style.RESET_ALL)
            subtitles = stl_subs
            temp_files.extend(stl_subs)

    needs_final_mkvmerge = bool(subtitles or selected_audios)
    video_save_name = f"{output_stem}.__video" if needs_final_mkvmerge else output_stem

    video_input_arg, temp_m3u8 = prepare_re_input(
        selected_video, tmp_work_dir, video_save_name
    )
    if temp_m3u8:
        temp_files.append(temp_m3u8)

    video_file = run_n_m3u8dl_re(
        paths=paths,
        input_arg=video_input_arg,
        save_dir=save_dir,
        save_name=video_save_name,
        tmp_dir=tmp_work_dir,
        mux_mkv=True,
        select_video=args.select_video,
        select_audio=args.select_audio,
    )
    if needs_final_mkvmerge:
        temp_files.append(video_file)

    extra_audio_files: list[tuple[Path, str, str]] = []
    for audio_track in selected_audios:
        audio_save_name = f"{output_stem}.__audio_{audio_track.index}"
        if audio_track.source_type == "iq-lid-amp4":
            if not iq_ctx:
                raise RuntimeError("Audio iq-lid-amp4 membutuhkan sesi iq.com/play/...")
            audio_file = download_iq_fs_audio(
                audio_track=audio_track,
                iq_ctx=iq_ctx,
                paths=paths,
                work_dir=tmp_work_dir,
                save_name=audio_save_name,
                video_bid=selected_video.bid,
            )
        else:
            audio_input, temp_audio_m3u8 = prepare_re_input(
                audio_track, tmp_work_dir, audio_save_name
            )
            if temp_audio_m3u8:
                temp_files.append(temp_audio_m3u8)
            audio_file = run_n_m3u8dl_re(
                paths=paths,
                input_arg=audio_input,
                save_dir=save_dir,
                save_name=audio_save_name,
                tmp_dir=tmp_work_dir,
                mux_mkv=False,
            )
        temp_files.append(audio_file)
        lang_code, track_name = infer_audio_language(audio_track.name, lid=audio_track.lid)
        extra_audio_files.append((audio_file, lang_code, track_name))

    if needs_final_mkvmerge:
        mkvmerge_exe = resolve_binary(paths["mkvmerge"], ("mkvmerge.exe", "mkvmerge"))
        if not mkvmerge_exe:
            raise FileNotFoundError(
                f"mkvmerge tidak ditemukan di '{paths['mkvmerge']}' maupun PATH."
            )
        final_mkv = save_dir / f"{output_stem}.mkv"
        cmd = build_mkvmerge_command(
            mkvmerge_exe=mkvmerge_exe,
            output_mkv=final_mkv,
            video_file=video_file,
            extra_audio_files=extra_audio_files,
            subtitles=subtitles,
            default_sub_lang=args.default_sub,
        )
        run_mkvmerge(cmd)
        print(Fore.GREEN + f"\nSelesai! File MKV akhir: {final_mkv}" + Style.RESET_ALL)
    else:
        print(Fore.GREEN + f"\nSelesai! File MKV akhir: {video_file}" + Style.RESET_ALL)

    if not args.keep_temp:
        for tf in temp_files:
            if tf.is_file():
                tf.unlink()
        for d in (tmp_work_dir, save_dir / f"{output_stem}.__subs"):
            if d.is_dir():
                shutil.rmtree(d, ignore_errors=True)

    return 0


def main() -> int:
    """CLI entrypoint with interactive repeat loop."""
    args = parse_args()
    paths = load_paths_config(Path(args.config) if args.config else None)

    # Single-shot when explicit CLI URL/dash or mux-only flags are provided.
    if args.dash or args.mux_subs_only:
        return run_once(args, paths)

    while True:
        try:
            rc = run_once(args, paths)
        except KeyboardInterrupt:
            print("\nDibatalkan oleh pengguna.")
            return 130
        except Exception as exc:
            print(Fore.RED + f"\nTerjadi error: {exc}" + Style.RESET_ALL)
            rc = 1

        try:
            again = input(
                Fore.CYAN
                + "\nIngin mengeksekusi / mengunduh lagi? (y/n) [Enter = ya, n = keluar]: "
                + Style.RESET_ALL
            ).strip().lower()
        except EOFError:
            return rc

        if again in {"n", "no", "q", "quit", "exit", "keluar", "tidak"}:
            return rc


if __name__ == "__main__":
    sys.exit(main())
