#!/usr/bin/env python3
"""unastatv.py — ganti semua link relay astatv dengan URL sumber publik asli.

Latar: domain relay ``astatv.karaa.web.id`` diblokir, jadi playlist tidak boleh
lagi menunjuk ke sana. Setiap channel astatv punya URL sumber publik asli yang
tersimpan di project astatv; snapshot-nya dibawa di ``astatv_sources.json``
(id, url, ua, ref, kid/key ClearKey, logo, dsb.) supaya pipeline tidak
bergantung jaringan ke domain yang diblokir.

Yang dilakukan per entri playlist yang URL-nya astatv:

* URL  ``/api/s/<id>.m3u8`` / ``/api/h/<id>.m3u8`` / ``.mpd``  diganti URL
  sumber asli dari snapshot.
* ``tvg-logo`` yang menunjuk astatv (``/api/lg?t=...`` atau ``/logo/<id>.png``)
  diganti logo asli dari snapshot (kosong -> atribut ikut kosong).
* User-Agent / Referer sumber ditulis sebagai ``#EXTVLCOPT`` bila entri belum
  memakainya.
* Entri yang sumbernya MPD: ``#KODIPROP inputstreamaddon`` +
  ``manifest_type=dash``; kalau ada kunci ClearKey (kid+key) ditambah
  ``license_type=org.w3.clearkey`` + ``license_key=<kid>:<key>``. Properti
  lama warisan relay astatv dibersihkan dulu supaya tidak salah pasang.
* Entri tanpa sumber publik / Widevine tanpa ClearKey dibuang (tidak bisa
  diputar tanpa relay).

Pakai:
    python3 update-script/unastatv.py dhanytv.m3u --write
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

SNAPSHOT = Path(__file__).with_name('astatv_sources.json')

AST_URL_RE = re.compile(
    r'https?://(?:[a-z0-9.-]*\.)?(?:astatv\.karaa\.web\.id|astatv(?:-api)?\.pages\.dev)'
    r'/api/(?:s|h)/([^./"]+)\.(?:m3u8|mpd)', re.I)
AST_LOGO_RE = re.compile(
    r'https?://(?:[a-z0-9.-]*\.)?(?:astatv\.karaa\.web\.id|astatv(?:-api)?\.pages\.dev)'
    r'/(?:api/lg\?t=[^"\s]+|logo/[^"\s]+)', re.I)
DASH_URL_RE = re.compile(r'\.mpd($|[?#])', re.I)

PROP_RE = re.compile(
    r'^#KODIPROP:(inputstream(?:addon)?=|inputstream\.adaptive\.'
    r'(?:manifest_type|license_type|license_key)=)', re.I)
UA_RE = re.compile(r'^#EXTVLCOPT:http-user-agent=', re.I)
REF_RE = re.compile(r'^#EXTVLCOPT:http-referrer=', re.I)


def load_snapshot() -> dict:
    data = json.loads(SNAPSHOT.read_text(encoding='utf-8'))
    return {str(c['id']): c for c in data}


def is_astatv_url(url: str) -> bool:
    return bool(AST_URL_RE.search(url or ''))


def build_props(c: dict, url: str) -> list[str]:
    props: list[str] = []
    if DASH_URL_RE.search(url):
        props.append('#KODIPROP:inputstreamaddon=inputstream.adaptive')
        props.append('#KODIPROP:inputstream.adaptive.manifest_type=dash')
        if c.get('kid') and c.get('key'):
            props.append('#KODIPROP:inputstream.adaptive.license_type=org.w3.clearkey')
            props.append(f"#KODIPROP:inputstream.adaptive.license_key={c['kid']}:{c['key']}")
    return props


def esc(s) -> str:
    return str(s or '').replace('&', '&amp;').replace('"', '&quot;')


def process(text: str, snap: dict) -> tuple[str, dict]:
    lines = text.splitlines()
    out: list[str] = []
    stats = {'replaced': 0, 'logo': 0, 'dropped': 0, 'missing': 0}
    dropped_names: list[str] = []
    cur_extinf: int | None = None   # index di out dari baris #EXTINF aktif
    cur_id: str | None = None
    cur_url_idx: int | None = None

    def flush_block_done():
        nonlocal cur_extinf, cur_id, cur_url_idx
        cur_extinf = cur_id = cur_url_idx = None

    i = 0
    n = len(lines)
    while i < n:
        line = lines[i]
        if line.startswith('#EXTINF'):
            cur_extinf = len(out)
            cur_id = (re.search(r'tvg-id="([^"]*)"', line) or [None, ''])[1]
            out.append(line)
            i += 1
            continue
        m = AST_URL_RE.search(line) if not line.startswith('#') else None
        if m and cur_extinf is not None:
            cid = m.group(1)
            c = snap.get(cid)
            if c is None or not c.get('url'):
                stats['missing'] += 1
                # buang blok: EXTINF + direktif yang menyertainya
                start = cur_extinf
                while start > 0 and out[start - 1].startswith('#') \
                        and not out[start - 1].startswith('#EXTINF'):
                    start -= 1
                del out[start:]
                flush_block_done()
                i += 1
                continue
            if (c.get('drmType') or '').lower() == 'widevine' and not (c.get('kid') and c.get('key')):
                stats['dropped'] += 1
                dropped_names.append(c.get('name') or cid)
                start = cur_extinf
                while start > 0 and out[start - 1].startswith('#') \
                        and not out[start - 1].startswith('#EXTINF'):
                    start -= 1
                del out[start:]
                flush_block_done()
                i += 1
                continue

            url = c['url'].strip()
            # logo astatv -> logo asli
            extinf = out[cur_extinf]
            new_logo, logo_n = AST_LOGO_RE.subn(lambda _m: esc(c.get('logo') or ''), extinf)
            if logo_n:
                stats['logo'] += logo_n
                out[cur_extinf] = new_logo

            # direktif lama warisan relay dibersihkan, lalu dibangun ulang
            directives = [l for l in out[cur_extinf + 1:] if not PROP_RE.match(l)]
            del out[cur_extinf + 1:]
            ua = c.get('ua') or ''
            ref = c.get('ref') or ''
            if ua and not any(UA_RE.match(l) for l in directives):
                directives.insert(0, f'#EXTVLCOPT:http-user-agent={ua}')
            if ref and not any(REF_RE.match(l) for l in directives):
                directives.append(f'#EXTVLCOPT:http-referrer={ref}')

            out.extend(directives + build_props(c, url))
            out.append(url)
            stats['replaced'] += 1
            flush_block_done()
            i += 1
            continue
        out.append(line)
        i += 1

    report = dict(stats)
    report['dropped_names'] = dropped_names[:20]

    # Pass global logo: EXTINF mana pun yang masih menunjuk logo astatv
    # (blok URL-nya bisa saja bukan astatv) diganti logo asli dari snapshot.
    def fix_logo_line(line: str) -> str:
        if not AST_LOGO_RE.search(line):
            return line
        cid = (re.search(r'tvg-id="([^"]*)"', line) or [None, ''])[1]
        c = snap.get(cid) or snap.get(cid.lstrip('i')) or {}
        return AST_LOGO_RE.sub(lambda _m: esc(c.get('logo') or ''), line)

    out = [fix_logo_line(l) if l.startswith('#EXTINF') else l for l in out]
    stats['logo'] += sum(1 for a, b in zip(lines, out) if a != b and a.startswith('#EXTINF'))

    return '\n'.join(out) + ('\n' if text.endswith('\n') else ''), report


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument('playlist')
    ap.add_argument('--write', action='store_true')
    ap.add_argument('--report')
    a = ap.parse_args()

    text = open(a.playlist, encoding='utf-8', errors='replace').read()
    new_text, rep = process(text, load_snapshot())
    before = sum(1 for _ in AST_URL_RE.finditer(text))
    after = sum(1 for _ in AST_URL_RE.finditer(new_text))
    print(f"{a.playlist}: astatv {before} -> {after} | "
          f"ganti URL: {rep['replaced']}, logo: {rep['logo']}, "
          f"buang (tanpa sumber/Widevine): {rep['dropped']}+{rep['missing']}")
    if a.report:
        Path(a.report).write_text(json.dumps(rep, ensure_ascii=False, indent=1),
                                  encoding='utf-8')
    if a.write:
        open(a.playlist, 'w', encoding='utf-8').write(new_text)
    return 0


if __name__ == '__main__':
    sys.exit(main())
