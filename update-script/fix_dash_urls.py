#!/usr/bin/env python3
"""fix_dash_urls.py — buat entri DASH astatv benar-benar terbaca sebagai DASH.

Masalah yang diperbaiki
-----------------------
astatv menyajikan manifest MPEG-DASH di balik path ``/api/s/<id>.m3u8``.
``tag_dash.py`` hanya menempelkan ``#KODIPROP:manifest_type=mpd`` — cukup untuk
Kodi/VLC, tetapi **player yang tidak membaca KODIPROP** (Televizo, IPTV Smarters,
TiviMate, OttPlayer) menentukan demuxer dari ekstensi URL. Bagi mereka entri itu
HLS, jadi selalu gagal.

astatv juga melayani path ``/api/s/<id>.mpd`` dengan ``Content-Type:
application/dash+xml``. Dengan menulis ekstensi yang jujur, semua player memilih
parser DASH tanpa perlu membaca KODIPROP.

Kanal DASH ber-ClearKey juga diberi kunci statis ``kid:key`` (hex) dari
``/api/ck/<id>`` supaya Kodi (InputStream Adaptive) dan OTT Navigator bisa
mendekripsi tanpa server lisensi.

Yang dikerjakan per entri astatv ``type=dash``:
  * URL ``/api/s/<id>.m3u8``         -> ``/api/s/<id>.mpd``
  * ``manifest_type=mpd`` + ``inputstreamaddon`` ditambahkan (idempoten)
  * ClearKey: ``license_type=clearkey`` + ``license_key=<kid>:<key>``
  * Widevine: hanya penanda tipe, tanpa kunci (tidak bisa didekripsi publik)

Pemakaian:
    python3 update-script/fix_dash_urls.py dhanytv.m3u --write --report out.json
"""
from __future__ import annotations

import argparse
import base64
import concurrent.futures as futures
import json
import re
import ssl
import sys
import time
import urllib.request
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/122.0 Safari/537.36")
DEFAULT_BASE = "https://astatv.karaa.web.id"
CTX = ssl.create_default_context()
CTX.check_hostname = False
CTX.verify_mode = ssl.CERT_NONE

DASH_PROP = "#KODIPROP:inputstream.adaptive.manifest_type=mpd"
ADDON_PROP = "#KODIPROP:inputstreamaddon=inputstream.adaptive"
INSTREAM_PROP = "#KODIPROP:inputstream=inputstream.adaptive"
KEY_TYPE_PROP = "#KODIPROP:inputstream.adaptive.license_type=org.w3.clearkey"
KEY_PROP_PREFIX = "#KODIPROP:inputstream.adaptive.license_key="

S_URL_RE = re.compile(r"^(?P<base>https?://[^/]+)/api/s/(?P<id>\d+)\.(?:m3u8|mpd)(?P<query>\?[^\s]*)?$")
PROP_KEY_RE = re.compile(r"^#KODIPROP:inputstream\.adaptive\.(manifest_type|license_type|license_key)=", re.I)


@dataclass
class Block:
    extinf: str
    props: List[str]
    url: str

    def render(self) -> str:
        return "\n".join([self.extinf, *self.props, self.url])


def http_json(url: str, timeout: float = 90.0):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=timeout, context=CTX) as r:
        return json.loads(r.read().decode("utf-8", "replace"))


def b64url_to_hex(value: str) -> str:
    """KID/K dari ClearKey (base64url tanpa padding) -> hex seperti di MPD."""
    pad = "=" * (-len(value) % 4)
    return base64.urlsafe_b64decode(value + pad).hex()


def fetch_clearkey(base: str, cid: str) -> Optional[str]:
    """Kembalikan 'kid:key' (hex) dari /api/ck/<id>, atau None."""
    try:
        payload = http_json(f"{base}/api/ck/{cid}", timeout=20)
    except Exception:  # noqa: BLE001
        return None
    keys = payload.get("keys") or []
    pairs = []
    for item in keys:
        kid, key = item.get("kid"), item.get("k")
        if not kid or not key:
            continue
        try:
            pairs.append(f"{b64url_to_hex(kid)}:{b64url_to_hex(key)}")
        except Exception:  # noqa: BLE001
            continue
    return ",".join(pairs) if pairs else None


def head_is_dash(url: str, timeout: float = 20.0, attempts: int = 3) -> bool:
    """True bila endpoint .mpd-nya sendiri menyajikan manifest DASH.

    Yang diuji adalah URL tujuan (``/api/s/<id>.mpd``), bukan ``.m3u8``,
    supaya keputusan hanya bergantung pada endpoint yang akan ditulis.
    Server astatv kadang membalas 5xx saat sibuk, jadi diulang beberapa kali.
    """
    probe = S_URL_RE.sub(r"\g<base>/api/s/\g<id>.mpd", url)
    for i in range(attempts):
        try:
            req = urllib.request.Request(probe, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=timeout, context=CTX) as r:
                ctype = (r.headers.get("Content-Type") or "").lower()
                if "dash" in ctype:
                    return True
                head = r.read(400).decode("utf-8", "replace")
                if head.lstrip().startswith("<?xml") and "<MPD" in head:
                    return True
        except Exception:  # noqa: BLE001
            pass
        time.sleep(1.5 * (i + 1))
    return False


def load_metadata(base: str) -> Dict[str, Tuple[str, str]]:
    """id -> (type, drm) dari /api/channels (termasuk kanal mati: all=1)."""
    out: Dict[str, Tuple[str, str]] = {}
    payload = None
    for attempt in range(2):
        try:
            payload = http_json(f"{base}/api/channels?all=1", timeout=60)
            break
        except Exception as exc:  # noqa: BLE001
            print(f"WARN: metadata astatv gagal ({exc})", file=sys.stderr)
            time.sleep(2 * (attempt + 1))
    if payload is None:
        return out
    chans = payload["channels"] if isinstance(payload, dict) else payload
    for c in chans:
        out[str(c.get("id"))] = ((c.get("type") or "").lower(),
                                 (c.get("drm") or "none").lower())
    return out


def parse(text: str) -> Tuple[str, List[object]]:
    """Header + daftar urut: str (baris apa adanya) atau Block (satu kanal)."""
    header = "#EXTM3U"
    items: List[object] = []
    cur_extinf: Optional[str] = None
    cur_props: List[str] = []

    for raw in text.splitlines():
        line = raw.strip()
        if not line:
            continue
        if line.startswith("#EXTM3U") and header == "#EXTM3U" and not items and cur_extinf is None:
            header = line
            continue
        if line.startswith("#EXTINF"):
            cur_extinf, cur_props = line, []
            continue
        if line.startswith("#"):
            if cur_extinf is not None:
                cur_props.append(line)
            else:
                items.append(line)
            continue
        if cur_extinf is not None:
            items.append(Block(cur_extinf, cur_props, line))
            cur_extinf, cur_props = None, []
        else:
            items.append(line)
    if cur_extinf is not None:  # EXTINF tanpa URL: biarkan apa adanya
        items.append(cur_extinf)
        items.extend(cur_props)
    return header, items


def fetch_mpd_kids(base: str, cid: str, timeout: float = 20.0) -> Optional[set[str]]:
    """KID aktif (hex lowercase) dari MPD kanal; None bila MPD tak terbaca."""
    try:
        req = urllib.request.Request(f"{base}/api/s/{cid}.mpd", headers={"User-Agent": UA})
        with urllib.request.urlopen(req, timeout=timeout, context=CTX) as r:
            body = r.read().decode("utf-8", "replace")
    except Exception:  # noqa: BLE001
        return None
    return {k.lower().replace("-", "")
            for k in re.findall(r'default_KID="([0-9A-Fa-f-]{32,36})"', body)}


def rewrite(items: List[object], meta: Dict[str, Tuple[str, str]],
            keys: Dict[str, Optional[str]], base: str,
            mpd_kids: Dict[str, Optional[set]]) -> Tuple[List[str], dict]:
    stats = {"total": 0, "dash": 0, "url_fixed": 0,
             "clearkey": 0, "widevine": 0, "rewritten": 0}
    out: List[str] = []
    for b in items:
        if isinstance(b, str):
            out.append(b)
            continue
        stats["total"] += 1
        m = S_URL_RE.match(b.url)
        cid = m.group("id") if m else ""
        ctype, cdrm = meta.get(cid, ("", ""))
        tagged = any(p.startswith("#KODIPROP:inputstream.adaptive.manifest_type=mpd")
                     for p in b.props)
        if ctype != "dash":
            if not (tagged and head_is_dash(b.url)):
                out.append(b.render())
                continue
            ctype = "dash"
        stats["dash"] += 1
        changed = False

        if not b.url.split("?")[0].endswith(".mpd"):
            b.url = S_URL_RE.sub(r"\g<base>/api/s/\g<id>.mpd", b.url)
            stats["url_fixed"] += 1
            changed = True

        props = [p for p in b.props if not PROP_KEY_RE.match(p)]
        # Metadata astatv bisa bilang drm=none walau MPD tetap terenkripsi
        # (mis. NBA TV / fubo). Jadi keberadaan kunci di /api/ck yang
        # menentukan, bukan hanya kolom drm.
        key = keys.get(cid) or ""
        pairs = [p for p in key.split(",") if p]
        wants_key = cdrm == "clearkey" or bool(pairs)
        props.append(ADDON_PROP)
        props.append(INSTREAM_PROP)
        props.append(DASH_PROP)
        # Kunci statis hanya sah bila KID-nya ada di MPD. Kalau MPD memakai
        # KID lain (rotasi), serahkan ke server JWK astatv.
        kids = mpd_kids.get(cid)
        if len(pairs) == 1 and kids and pairs[0].split(":", 1)[0] not in kids:
            stats["kid_rotated"] = stats.get("kid_rotated", 0) + 1
            pairs = []

        if wants_key and pairs:
            if len(pairs) == 1:
                props.append(KEY_TYPE_PROP)
                props.append(KEY_PROP_PREFIX + pairs[0])
                stats["clearkey"] += 1
            else:
                # Beberapa KID aktif dalam satu kanal: server JWK astatv yang
                # memilih kunci yang berlaku, jadi pakai URL lisensi.
                props.append(KEY_TYPE_PROP)
                props.append(f"{KEY_PROP_PREFIX}{base}/api/ck/{cid}")
                stats["clearkey_url"] = stats.get("clearkey_url", 0) + 1
        if not pairs and cdrm == "widevine":
            props.append("#KODIPROP:inputstream.adaptive.license_type=com.widevine.alpha")
            stats["widevine"] += 1

        # EXTINF -> props -> URL, tanpa duplikat, urutan stabil
        deduped: List[str] = []
        seen = set()
        for p in props:
            if p in seen:
                continue
            seen.add(p)
            deduped.append(p)
        if deduped != b.props:
            changed = True
        b.props = deduped
        if changed:
            stats["rewritten"] += 1
        out.append(b.render())
    return out, stats


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("playlist")
    ap.add_argument("--write", action="store_true")
    ap.add_argument("--base", default=DEFAULT_BASE)
    ap.add_argument("--report", default="")
    args = ap.parse_args()

    text = open(args.playlist, encoding="utf-8", errors="replace").read()
    header, items = parse(text)
    meta = load_metadata(args.base)
    if not meta:
        print("WARN: metadata astatv tidak terbaca — mode fallback (penanda + HEAD)",
              file=sys.stderr)

    dash_ids = sorted({
        S_URL_RE.match(b.url).group("id")
        for b in items
        if isinstance(b, Block) and S_URL_RE.match(b.url)
        and (
            meta.get(S_URL_RE.match(b.url).group("id"), ("", ""))[0] == "dash"
            or any(p.startswith("#KODIPROP:inputstream.adaptive.manifest_type=mpd") for p in b.props)
        )
    })
    print(f"entri DASH astatv: {len(dash_ids)}", flush=True)
    keys: Dict[str, Optional[str]] = {}
    with futures.ThreadPoolExecutor(max_workers=8) as pool:
        for cid, key in zip(dash_ids, pool.map(lambda i: fetch_clearkey(args.base, i), dash_ids)):
            keys[cid] = key

    mpd_kids: Dict[str, Optional[set]] = {}
    if dash_ids:
        with futures.ThreadPoolExecutor(max_workers=8) as pool:
            for cid, kids in zip(dash_ids, pool.map(lambda i: fetch_mpd_kids(args.base, i), dash_ids)):
                mpd_kids[cid] = kids

    lines, stats = rewrite(items, meta, keys, args.base, mpd_kids)
    body = header + "\n\n" + "\n\n".join(lines) + "\n"
    print(json.dumps(stats, indent=1))
    if args.write:
        open(args.playlist, "w", encoding="utf-8", newline="\n").write(body)
        print(f"ditulis: {args.playlist}")
    if args.report:
        json.dump({**stats, "ids": dash_ids}, open(args.report, "w"), indent=1)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
