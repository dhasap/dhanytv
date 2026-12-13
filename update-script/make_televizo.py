#!/usr/bin/env python3
"""make_televizo.py — generator playlist M3U khusus APK Televizo.

Aturan mengikuti /tmp/qc/televizo/SPEC.md (bagian "Rekomendasi implementasi"):

  * Baris pertama  : #EXTM3U url-tvg="..." x-tvg-url="..." (dua atribut, satu baris).
  * Per entri      : #EXTINF:-1 tvg-id= tvg-logo= group-title=,Nama
                     (tvg-id, tvg-logo, group-title, dan nama dipertahankan apa adanya).
  * Header kanal   : #EXTVLCOPT:http-user-agent, http-referrer, http-referer
                     tepat setelah #EXTINF dan sebelum URL. Dua ejaan referer
                     dikirim sekaligus (developer menulis "http-referer",
                     konvensi VLC/Kodi menulis "http-referrer").
  * #KODIPROP      : tetap dipertahankan untuk Kodi, tetapi tidak diandalkan
                     untuk Televizo (Televizo berbasis media3/ExoPlayer).
  * DASH .mpd      : boleh apa adanya, TANPA DRM. Kanal DASH ber-DRM
                     (ClearKey/Widevine/CENC) dikeluarkan dari kedua varian.
  * Catch-up       : tidak ada tag catchup (diatur manual di aplikasi).
  * Varian ID-only : hanya menyaring entri; nama grup tidak diubah.

Hanya stdlib. Pemakaian:

    python3 make_televizo.py INPUT.m3u \
        --out-full out/dhanytv-televizo.m3u8 \
        --out-id   out/dhanytv-televizo-id.m3u8 \
        --epg-url  https://raw.githubusercontent.com/dhasap/dhanytv/main/epg.xml \
        --report   out/report.json
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

DEFAULT_EPG_URL = "https://raw.githubusercontent.com/dhasap/dhanytv/main/epg.xml"

# Grup yang dianggap "Indonesia" untuk varian Indonesia-only (SPEC §6).
DEFAULT_ID_GROUPS = ("Indonesia Channels", "Local Channels", "TVRI")
# tvg-id berakhiran .id juga dianggap Indonesia (mis. ANTV.id, TVRI.id).
DEFAULT_ID_SUFFIX = ".id"

# Atribut EXTINF yang urutannya dinormalkan (sisanya mengikuti urutan asli).
CANON_ORDER = ("tvg-id", "tvg-name", "tvg-logo", "group-title")

# Penanda DRM pada nilai #KODIPROP.
KODIPROP_DRM_RE = re.compile(
    r"(clearkey|widevine|playready|license_key|license_type|drm_legacy|"
    r"edef8ba9|9a04f079|drm[=/])",
    re.IGNORECASE,
)
# Penanda DRM yang terbaca dari URL/segmen MPD (CENC = Common Encryption).
URL_DRM_RE = re.compile(
    r"(cenc|widevine|clearkey|playready|wv_drm|_drm|/drm/|drm[-_]?live)",
    re.IGNORECASE,
)

ATTR_RE = re.compile(r'\s*([A-Za-z0-9_.\-]+)="([^"]*)"')
URL_RE = re.compile(r"^[A-Za-z][A-Za-z0-9+.\-]*://")
URL_EXT_RE = re.compile(r"\.mpd(?:[?#]|$)", re.IGNORECASE)


@dataclass
class Entry:
    """Satu kanal: atribut EXTINF, baris tag, dan URL."""

    attrs: List[Tuple[str, str]] = field(default_factory=list)
    name: str = ""
    tags: List[str] = field(default_factory=list)  # baris '#' di antara EXTINF dan URL
    url: str = ""
    line_no: int = 0

    def get(self, key: str, default: str = "") -> str:
        for k, v in self.attrs:
            if k.lower() == key.lower():
                return v
        return default

    @property
    def tvg_id(self) -> str:
        return self.get("tvg-id").strip()

    @property
    def group(self) -> str:
        return self.get("group-title").strip()


def parse_extinf(line: str) -> Tuple[str, List[Tuple[str, str]], str]:
    """Pecah #EXTINF jadi (durasi, atribut berurutan, nama kanal)."""
    body = line[len("#EXTINF:"):] if line.startswith("#EXTINF:") else line
    dur_match = re.match(r"\s*(-?\d+(?:\.\d+)?)", body)
    dur = dur_match.group(1) if dur_match else "-1"
    rest = body[dur_match.end():] if dur_match else body

    attrs: List[Tuple[str, str]] = []
    pos = 0
    while True:
        m = ATTR_RE.match(rest, pos)
        if not m:
            break
        attrs.append((m.group(1), m.group(2)))
        pos = m.end()

    tail = rest[pos:]
    if tail.startswith(","):
        tail = tail[1:]
    name = tail.strip()
    return dur, dedupe_attrs(attrs), name


def dedupe_attrs(attrs: List[Tuple[str, str]]) -> List[Tuple[str, str]]:
    """Buang atribut kembar, pertahankan kemunculan pertama."""
    seen = set()
    out = []
    for k, v in attrs:
        lk = k.lower()
        if lk in seen:
            continue
        seen.add(lk)
        out.append((k, v))
    return out


def parse_playlist(path: str) -> Tuple[Dict[str, str], List[Entry]]:
    """Baca file M3U menjadi header + daftar entri.

    Toleran terhadap urutan: tag #EXTVLCOPT/#KODIPROP boleh muncul sebelum
    maupun sesudah #EXTINF (dua-duanya ada di dhanytv.m3u).
    """
    header: Dict[str, str] = {}
    entries: List[Entry] = []
    pending: List[str] = []      # tag yang menunggu #EXTINF berikutnya
    current: Optional[Entry] = None

    def flush() -> None:
        nonlocal current
        if current is not None and current.url:
            entries.append(current)
        current = None

    with open(path, "r", encoding="utf-8", errors="replace") as fh:
        for line_no, raw in enumerate(fh, 1):
            line = raw.strip()
            if not line:
                continue
            if line.startswith("#EXTM3U"):
                for m in re.finditer(r'([A-Za-z0-9_\-]+)="([^"]*)"', line):
                    header[m.group(1)] = m.group(2)
                continue
            if line.startswith("#EXTINF"):
                flush()
                dur, attrs, name = parse_extinf(line)
                current = Entry(attrs=attrs, name=name, tags=list(pending),
                                line_no=line_no)
                pending = []
                continue
            if line.startswith("#"):
                # Tag tambahan: menempel ke entri aktif, atau menunggu EXTINF.
                # Entri yang URL-nya sudah terbaca dianggap selesai, jadi tag
                # sesudahnya milik entri berikutnya (pola dhanytv.m3u).
                if current is not None and current.url:
                    flush()
                if current is not None:
                    current.tags.append(line)
                else:
                    pending.append(line)
                continue
            # Baris URL.
            if current is not None:
                current.url = line
            else:
                pending.append(line)  # URL tanpa EXTINF: diabaikan nanti
    flush()
    return header, entries


# ---------------------------------------------------------------- header HTTP

def _split_kodi_headers(value: str) -> Dict[str, str]:
    """Parse 'Referer=...|Origin=...|User-Agent=...' jadi dict huruf kecil."""
    out: Dict[str, str] = {}
    for part in value.split("|"):
        if "=" not in part:
            continue
        k, v = part.split("=", 1)
        k = k.strip().lower()
        v = v.strip().strip('"')
        if k and v and k not in out:
            out[k] = v
    return out


def _extvlocopt_map(tags: List[str]) -> Dict[str, str]:
    """Ambil #EXTVLCOPT:key=value jadi dict (kunci huruf kecil)."""
    out: Dict[str, str] = {}
    for tag in tags:
        if not tag.upper().startswith("#EXTVLCOPT:"):
            continue
        body = tag.split(":", 1)[1]
        if "=" not in body:
            continue
        k, v = body.split("=", 1)
        k = k.strip().lower()
        v = v.strip().strip('"')
        if k and k not in out:
            out[k] = v
    return out


def _kodi_and_http_headers(tags: List[str]) -> Dict[str, str]:
    """Gabungkan header dari #KODIPROP stream_headers dan #EXTHTTP (JSON)."""
    out: Dict[str, str] = {}
    for tag in tags:
        upper = tag.upper()
        if upper.startswith("#KODIPROP:"):
            body = tag.split(":", 1)[1]
            if "=" not in body:
                continue
            key, value = body.split("=", 1)
            if "stream_headers" in key.lower():
                for k, v in _split_kodi_headers(value).items():
                    out.setdefault(k, v)
        elif upper.startswith("#EXTHTTP:"):
            body = tag.split(":", 1)[1].strip()
            try:
                data = json.loads(body)
            except (ValueError, TypeError):
                continue
            if isinstance(data, dict):
                for k, v in data.items():
                    if isinstance(v, str) and v.strip():
                        out.setdefault(k.strip().lower(), v.strip())
    return out


def patch_headers(entry: Entry) -> Tuple[List[str], List[str]]:
    """Bangun baris #EXTVLCOPT untuk satu entri.

    Kembalikan (baris_tag, daftar_alasan_tambalan). Aturan:
      * UA dan referer diambil dari #EXTVLCOPT; kalau tidak ada, dari
        #KODIPROP stream_headers / #EXTHTTP (itu yang dibaca Kodi saja);
      * referer selalu dikirim dalam DUA ejaan;
      * kunci #EXTVLCOPT lain (mis. http-origin) dipertahankan.
    """
    opts = _extvlocopt_map(entry.tags)
    external = _kodi_and_http_headers(entry.tags)
    reasons: List[str] = []

    ua = opts.get("http-user-agent") or external.get("user-agent", "")
    referer = (opts.get("http-referrer") or opts.get("http-referer")
               or external.get("referer") or external.get("referrer", ""))
    origin = opts.get("http-origin") or external.get("origin", "")

    if not opts.get("http-user-agent") and ua:
        reasons.append("UA diambil dari KODIPROP/EXTHTTP")
    if not (opts.get("http-referrer") or opts.get("http-referer")) and referer:
        reasons.append("referer diambil dari KODIPROP/EXTHTTP")
    if referer and not (opts.get("http-referrer") and opts.get("http-referer")):
        reasons.append("pasangan ejaan referer dilengkapi")

    lines: List[str] = []
    if ua:
        lines.append(f"#EXTVLCOPT:http-user-agent={ua}")
    if referer:
        lines.append(f"#EXTVLCOPT:http-referrer={referer}")
        lines.append(f"#EXTVLCOPT:http-referer={referer}")
    if origin:
        lines.append(f"#EXTVLCOPT:http-origin={origin}")
    # Kunci lain yang tidak termasuk trio di atas, urutan asli.
    for tag in entry.tags:
        if not tag.upper().startswith("#EXTVLCOPT:"):
            continue
        body = tag.split(":", 1)[1]
        if "=" not in body:
            continue
        key = body.split("=", 1)[0].strip().lower()
        if key in {"http-user-agent", "http-referer", "http-referrer", "http-origin"}:
            continue
        lines.append(tag)
    return lines, reasons


# ------------------------------------------------------------------ klasifikasi

def is_dash(url: str) -> bool:
    """True bila URL menunjuk manifest MPEG-DASH (.mpd), termasuk ber-query."""
    return bool(URL_EXT_RE.search(url.split("#", 1)[0]))


def drm_reason(entry: Entry) -> Optional[str]:
    """Alasan entri harus dibuang karena DRM, atau None bila aman.

    Sumber bukti: nilai #KODIPROP (drm/clearkey/widevine/license_key), lalu
    penanda pada URL MPD (cenc, wv_drm, /drm/, ...). Entri non-DASH tidak
    pernah dinilai DRM walau ada KODIPROP aneh.
    """
    if not is_dash(entry.url):
        return None
    for tag in entry.tags:
        if not tag.upper().startswith("#KODIPROP:"):
            continue
        body = tag.split(":", 1)[1]
        if "=" not in body:
            continue
        key, value = body.split("=", 1)
        if "inputstreamaddon" in key.lower():  # cuma penunjuk addon Kodi
            continue
        m = KODIPROP_DRM_RE.search(f"{key}={value}")
        if m:
            # Laporkan skema DRM yang paling spesifik bila terbaca.
            skema = KODIPROP_DRM_RE.search(value)
            label = skema.group(1) if skema else m.group(1)
            label = {"clearkey": "ClearKey", "widevine": "Widevine",
                     "playready": "PlayReady"}.get(label.lower(), label)
            return f"KODIPROP ber-DRM ({label})"
    m = URL_DRM_RE.search(entry.url)
    if m:
        return f"penanda DRM pada URL ({m.group(1)})"
    return None


def is_indonesia(entry: Entry, groups: Tuple[str, ...], suffix: str) -> bool:
    """Entri Indonesia: grup cocok, atau tvg-id berakhiran sufiks negara."""
    if entry.group in groups:
        return True
    return bool(suffix) and entry.tvg_id.lower().endswith(suffix.lower())


# -------------------------------------------------------------------- render

def _q(value: str) -> str:
    """Escape tanda kutip mentah agar atribut M3U tidak pecah."""
    return value.replace('"', "'")


def render_entry(entry: Entry, extra_lines: List[str]) -> str:
    """Susun satu blok entri: EXTINF, EXTVLCOPT, KODIPROP, EXTHTTP, URL."""
    ordered = [(k, v) for k, v in entry.attrs if k.lower() in
               {c.lower() for c in CANON_ORDER}]
    ordered.sort(key=lambda kv: [c.lower() for c in CANON_ORDER].index(kv[0].lower()))
    rest = [(k, v) for k, v in entry.attrs
            if k.lower() not in {c.lower() for c in CANON_ORDER}]

    parts = ["#EXTINF:-1"]
    attrs = ordered + rest
    if not any(k.lower() == "tvg-logo" for k, _ in attrs):
        attrs = ordered[:2] + [("tvg-logo", "")] + ordered[2:] + rest
    for k, v in attrs:
        parts.append(f'{k}="{_q(v)}"')
    name = _q(entry.name or entry.get("tvg-name") or entry.tvg_id)
    head = " ".join(parts) + "," + name

    out = [head]
    out.extend(extra_lines)
    # KODIPROP dan tag lain dipertahankan (Kodi); tag catch-up dibuang.
    for tag in entry.tags:
        upper = tag.upper()
        if upper.startswith(("#EXTVLCOPT:", "#EXTINF", "#EXTM3U")):
            continue
        if upper.startswith(("#EXTGRP:",)) and entry.group:
            continue
        if "CATCHUP" in upper.replace("-", "").replace("_", ""):
            continue  # catchup, catch-up, catchup_source, ...
        out.append(tag)
    out.append(entry.url)
    return "\n".join(out)


def build_playlist(entries: List[Entry], epg_url: str) -> str:
    """Rakit isi file playlist lengkap dengan header EPG."""
    lines = [f'#EXTM3U url-tvg="{epg_url}" x-tvg-url="{epg_url}"', ""]
    for entry in entries:
        extra, _ = patch_headers(entry)
        lines.append(render_entry(entry, extra))
        lines.append("")
    return "\n".join(lines).rstrip("\n") + "\n"


# ------------------------------------------------------------------ validasi

def validate_output(path: str, expected: int) -> List[str]:
    """Baca ulang hasil dan periksa undang-undang playlist. Kembalikan error."""
    errors: List[str] = []
    with open(path, "r", encoding="utf-8") as fh:
        first = fh.readline().strip()
    if not first.startswith("#EXTM3U"):
        errors.append(f"{path}: baris pertama bukan #EXTM3U")
    if "url-tvg=" not in first or "x-tvg-url=" not in first:
        errors.append(f"{path}: header tidak memuat url-tvg dan x-tvg-url")
    _, entries = parse_playlist(path)
    if len(entries) != expected:
        errors.append(f"{path}: {len(entries)} entri, seharusnya {expected}")
    urls = [e.url for e in entries]
    if len(urls) != len(set(urls)):
        dup = {u for u in urls if urls.count(u) > 1}
        errors.append(f"{path}: {len(dup)} URL duplikat")
    for e in entries:
        if not e.tvg_id:
            errors.append(f"{path}:{e.line_no}: entri tanpa tvg-id ({e.name})")
            break
    return errors


# ------------------------------------------------------------------- EPG cek

def load_epg_ids(path: str) -> set:
    """Ambil himpunan <channel id="..."> dari XMLTV (dibaca bertahap)."""
    ids = set()
    pattern = re.compile(r'<channel\s+id="([^"]*)"')
    with open(path, "r", encoding="utf-8", errors="replace") as fh:
        for line in fh:
            if "<channel" in line:
                ids.update(pattern.findall(line))
    return ids


# ---------------------------------------------------------------------- main

def build_report(args, header, raw_entries, kept_full, kept_id, dropped_drm,
                 dropped_no_id, dropped_dup, patches, epg_ids) -> dict:
    """Susun laporan JSON: angka masuk/keluar, pembuangan, tambalan, EPG."""
    missing_epg = sorted({e.tvg_id for e in kept_full
                          if epg_ids is not None and e.tvg_id not in epg_ids})
    return {
        "input": os.path.abspath(args.input),
        "epg_url": args.epg_url,
        "versi_aturan": "SPEC.md 28-11-2026 (Televizo 1.9.9.44-d)",
        "jumlah_masuk": len(raw_entries),
        "header_masuk": header,
        "varian_penuh": {
            "file": os.path.abspath(args.out_full),
            "jumlah_keluar": len(kept_full),
            "dibuang_drm": len(dropped_drm),
            "dibuang_tanpa_tvg_id": len(dropped_no_id),
            "dibuang_duplikat": len(dropped_dup),
        },
        "varian_indonesia": {
            "file": os.path.abspath(args.out_id),
            "jumlah_keluar": len(kept_id),
            "filter_grup": list(args.id_groups),
            "filter_akhiran_tvg_id": args.id_suffix,
        },
        "drm_dibuang": dropped_drm,
        "tanpa_tvg_id_dibuang": dropped_no_id,
        "duplikat_dibuang": dropped_dup,
        "header_ditambal": patches,
        "jumlah_header_ditambal": len(patches),
        "epg": {
            "file": os.path.abspath(args.epg_file) if args.epg_file else None,
            "jumlah_channel_epg": len(epg_ids) if epg_ids is not None else None,
            "jumlah_tvg_id_tanpa_epg": len(missing_epg),
            "tvg_id_tanpa_epg": missing_epg,
        },
        "grup": sorted({e.group for e in kept_full if e.group}),
    }


def renumber_fallbacks(entries: List[Entry]) -> int:
    """Rapikan nomor fallback setelah entri DRM dibuang.

    Kalau sumber utama sebuah kanal ikut terbuang (DASH ber-DRM), salinan yang
    tersisa masih berlabel "(2)". Fungsi ini menomori ulang per kanal supaya
    entri pertama kembali memakai nama dasar dan sisanya (2), (3), …
    """
    try:
        import sort_channels as sc
    except Exception:  # pragma: no cover - hanya kalau file hilang
        return 0

    blocks: Dict[str, List[Entry]] = {}
    for e in entries:
        blocks.setdefault(sc.norm_key(e.name), []).append(e)

    used = {e.name.lower() for e in entries}
    changed = 0
    for items in blocks.values():
        base = sc.clean_display(items[0].name) or sc.strip_fallback(items[0].name) or items[0].name
        for n, e in enumerate(items):
            if n == 0:
                # Sumber utama asli (tanpa akhiran "(N)") tidak diganti namanya:
                # "SCTV HD" tetap "SCTV HD" supaya favorit user aman. Hanya
                # fallback yang naik jadi utama (berlabel "(2)") yang dirapikan.
                if not sc._RE_FALLBACK.search(e.name):
                    continue
                want = base
            else:
                m = sc._RE_FALLBACK.search(e.name)
                if m and int(m.group(1)) == n + 1:
                    continue  # nomor sudah benar
                want = f"{base} ({n + 1})"
            if e.name == want:
                continue
            if want.lower() in used and e.name.lower() != want.lower():
                continue  # jangan menabrak nama kanal lain
            used.discard(e.name.lower())
            used.add(want.lower())
            e.name = want
            changed += 1
    return changed


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(
        description="Generator playlist M3U untuk APK Televizo (lihat SPEC.md).")
    ap.add_argument("input", help="playlist M3U sumber")
    ap.add_argument("--out-full", required=True, help="keluaran varian penuh")
    ap.add_argument("--out-id", required=True, help="keluaran varian Indonesia-only")
    ap.add_argument("--epg-url", default=DEFAULT_EPG_URL,
                    help="URL EPG absolut (https) untuk url-tvg/x-tvg-url")
    ap.add_argument("--report", default=None, help="path laporan JSON")
    ap.add_argument("--epg-file", default=None,
                    help="epg.xml lokal untuk cek tvg-id (default: di samping input)")
    ap.add_argument("--id-groups", nargs="*", default=list(DEFAULT_ID_GROUPS),
                    help="nama grup yang dianggap Indonesia")
    ap.add_argument("--id-suffix", default=DEFAULT_ID_SUFFIX,
                    help="akhiran tvg-id Indonesia (default .id)")
    args = ap.parse_args(argv)

    if not args.epg_url.lower().startswith("https://"):
        print("peringatan: --epg-url bukan https absolut", file=sys.stderr)

    header, raw_entries = parse_playlist(args.input)
    if not raw_entries:
        print(f"gagal: tidak ada entri terbaca di {args.input}", file=sys.stderr)
        return 2

    # epg.xml: eksplisit, atau tebakan di samping file input.
    epg_ids = None
    if args.epg_file is None:
        guess = os.path.join(os.path.dirname(os.path.abspath(args.input)), "epg.xml")
        if os.path.exists(guess):
            args.epg_file = guess
    if args.epg_file:
        if os.path.exists(args.epg_file):
            epg_ids = load_epg_ids(args.epg_file)
        else:
            print(f"peringatan: epg file tidak ada: {args.epg_file}", file=sys.stderr)

    id_groups = tuple(args.id_groups)
    kept_full: List[Entry] = []
    kept_id: List[Entry] = []
    dropped_drm: List[dict] = []
    dropped_no_id: List[dict] = []
    dropped_dup: List[dict] = []
    patches: List[dict] = []
    seen_urls = set()

    for entry in raw_entries:
        reason = drm_reason(entry)
        if reason:
            dropped_drm.append({"nama": entry.name, "group": entry.group,
                                "tvg_id": entry.tvg_id, "url": entry.url,
                                "alasan": reason})
            continue
        if not entry.tvg_id:
            dropped_no_id.append({"nama": entry.name, "group": entry.group,
                                  "url": entry.url,
                                  "alasan": "tanpa tvg-id, EPG tidak bisa match"})
            continue
        if entry.url in seen_urls:
            dropped_dup.append({"nama": entry.name, "tvg_id": entry.tvg_id,
                                "url": entry.url, "alasan": "URL sudah dipakai entri lain"})
            continue
        seen_urls.add(entry.url)
        kept_full.append(entry)
        if is_indonesia(entry, id_groups, args.id_suffix):
            kept_id.append(entry)
        extra, reasons = patch_headers(entry)
        if reasons:
            patches.append({"nama": entry.name, "tvg_id": entry.tvg_id,
                            "alasan": reasons,
                            "ditambahkan": [ln for ln in extra
                                            if ln.lower().startswith("#extvlcopt")]})

    # Rapikan nomor fallback (kalau sumber utama ikut dibuang karena DRM).
    # Hanya varian penuh yang dinomori: kept_id memakai objek Entry yang sama,
    # jadi penomoran ulang pada subset akan merusak nama di varian penuh.
    renumbered = renumber_fallbacks(kept_full)
    for _lst in (kept_full, kept_id):
        _names = [e.name for e in _lst]
        if len(set(_names)) != len(_names):
            dup = sorted(n for n in set(_names) if _names.count(n) > 1)
            print(f"gagal: nama kanal ganda: {dup[:5]}", file=sys.stderr)
            return 3
    if renumbered:
        print(f"fallback dinomori ulang : {renumbered}")

    # Tulis kedua varian.
    for path in (args.out_full, args.out_id):
        os.makedirs(os.path.dirname(os.path.abspath(path)) or ".", exist_ok=True)
    with open(args.out_full, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(build_playlist(kept_full, args.epg_url))
    with open(args.out_id, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(build_playlist(kept_id, args.epg_url))

    # Validasi wajib sebelum laporan dianggap sah.
    errors = validate_output(args.out_full, len(kept_full))
    errors += validate_output(args.out_id, len(kept_id))
    if errors:
        for err in errors:
            print(f"VALIDASI GAGAL: {err}", file=sys.stderr)
        return 1

    report = build_report(args, header, raw_entries, kept_full, kept_id,
                         dropped_drm, dropped_no_id, dropped_dup, patches, epg_ids)
    report["varian_indonesia"]["jumlah_kandidat_indonesia"] = len(kept_id) + sum(
        1 for d in dropped_drm
        if d["group"] in id_groups or d["tvg_id"].lower().endswith(args.id_suffix.lower()))

    if args.report:
        os.makedirs(os.path.dirname(os.path.abspath(args.report)) or ".", exist_ok=True)
        with open(args.report, "w", encoding="utf-8") as fh:
            json.dump(report, fh, ensure_ascii=False, indent=2)
            fh.write("\n")

    print(f"masuk            : {len(raw_entries)} entri")
    print(f"penuh            : {len(kept_full)} entri -> {args.out_full}")
    print(f"indonesia-only   : {len(kept_id)} entri -> {args.out_id}")
    print(f"DRM dibuang      : {len(dropped_drm)}")
    print(f"tanpa tvg-id     : {len(dropped_no_id)}")
    print(f"duplikat         : {len(dropped_dup)}")
    print(f"header ditambal  : {len(patches)}")
    if epg_ids is not None:
        missing = report["epg"]["jumlah_tvg_id_tanpa_epg"]
        print(f"tvg-id tanpa EPG : {missing} (dari {len(epg_ids)} channel di epg.xml)")
    print("validasi         : lolos (jumlah, URL unik, tvg-id lengkap)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
