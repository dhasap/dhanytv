#!/usr/bin/env python3
"""Buang referensi tvg-logo yang file-nya tidak ada di host sendiri.

Latar: playlist sumber kadang memuat tvg-logo menunjuk ``astatv.karaa.web.id/logo/<id>.png``
padahal file logonya tidak ada di server (404). Player lalu menampilkan logo rusak/blank
meriah. Skrip ini memeriksa tiap URL logo unik milik host yang ditentukan (HEAD dulu,
fallback GET range) dan mengosongkan atribut tvg-logo entri yang 404/410.
Timeout/5xx/429/galat jaringan tidak dianggap mati.

Dipakai pipeline auto-update sebelum varian OTT/Televizo dibangun, supaya semua
turunan playlist bersih sekali jalan. Non-astatv / host lain tidak disentuh.
"""

from __future__ import annotations

import argparse
import concurrent.futures
import re
import sys
import urllib.error
import urllib.parse
import urllib.request

LOGO_RE = re.compile(r'(tvg-logo=")(https?://[^"]+)(")')
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/131.0 Safari/537.36"
TIMEOUT = 8


def find_logos(lines: list[str], host: str) -> dict[str, str]:
    """Kumpulkan URL logo unik milik ``host`` -> string URL."""
    found: dict[str, str] = {}
    for line in lines:
        if not line.startswith("#EXTINF"):
            continue
        m = LOGO_RE.search(line)
        if not m:
            continue
        url = m.group(2)
        if urllib.parse.urlparse(url).netloc != host:
            continue
        found[url] = url
    return found


# Hanya jawaban ini yang membuktikan file logo memang tidak ada. Timeout,
# 5xx, 429, galat jaringan dll. bisa sesaat — logo dibiarkan.
DEAD_CODES = (404, 410)


def check_url(url: str) -> tuple[str, bool]:
    """False hanya bila server menjawab 404/410; selain itu logo dipertahankan."""
    try:
        req = urllib.request.Request(url, method="HEAD", headers={"User-Agent": UA})
        with urllib.request.urlopen(req, timeout=TIMEOUT):
            return url, True
    except urllib.error.HTTPError as e:
        if e.code in (405, 501):
            # beberapa host menolak HEAD — coba GET kecil
            try:
                req = urllib.request.Request(url, headers={"User-Agent": UA, "Range": "bytes=0-99"})
                with urllib.request.urlopen(req, timeout=TIMEOUT):
                    return url, True
            except urllib.error.HTTPError as e2:
                return url, e2.code not in DEAD_CODES
            except Exception:
                return url, True
        return url, e.code not in DEAD_CODES
    except Exception:
        return url, True


def blank_bad_logos(lines: list[str], bad: set[str]) -> tuple[list[str], int]:
    """Kosongkan tvg-logo entri yang URL-nya masuk ``bad``. Return (baris baru, jumlah dibersihkan)."""
    out: list[str] = []
    cleaned = 0
    for line in lines:
        if line.startswith("#EXTINF"):
            m = LOGO_RE.search(line)
            if m and m.group(2) in bad:
                line = LOGO_RE.sub(lambda mm: mm.group(1) + mm.group(3), line)
                cleaned += 1
        out.append(line)
    return out, cleaned


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("m3u", help="file playlist yang diperiksa")
    ap.add_argument("--host", default="astatv.karaa.web.id",
                    help="host logo yang divalidasi (default: astatv.karaa.web.id)")
    ap.add_argument("--write", action="store_true", help="tulis hasil ke file asli")
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--report", help="simpan laporan JSON ke path ini")
    args = ap.parse_args()

    with open(args.m3u, encoding="utf-8") as f:
        lines = f.read().splitlines()

    logos = find_logos(lines, args.host)
    if not logos:
        print(f"fix_astatv_logos: 0 logo {args.host} — tidak ada yang dikerjakan")
        return 0

    results = []
    with concurrent.futures.ThreadPoolExecutor(args.workers) as ex:
        results = list(ex.map(check_url, logos))

    bad = {u for u, ok in results if not ok}
    report = {
        "host": args.host,
        "diperiksa": len(results),
        "mati_dikosongkan": len(bad),
        "ok": len(results) - len(bad),
        "url_mati": sorted(bad),
    }

    if bad:
        lines, cleaned = blank_bad_logos(lines, bad)
        report["entri_dibersihkan"] = cleaned
        if args.write:
            with open(args.m3u, "w", encoding="utf-8") as f:
                f.write("\n".join(lines) + "\n")

    if args.report:
        import json
        with open(args.report, "w", encoding="utf-8") as f:
            json.dump(report, f, ensure_ascii=False, indent=2)

    print(f"fix_astatv_logos [{args.m3u}]: {report['diperiksa']} logo diperiksa, "
          f"{report['mati_dikosongkan']} mati dibersihkan, {report['ok']} tetap")
    return 0


if __name__ == "__main__":
    sys.exit(main())
