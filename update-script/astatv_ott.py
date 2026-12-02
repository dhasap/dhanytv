#!/usr/bin/env python3
"""Tambahkan channel DASH/ClearKey astatv ke varian OTT sebagai HLS.

``cleanup_playlist.py`` membuang SEMUA entri DASH dari ``dhanytv-ott.m3u``
karena player OTT (web, Televizo, Smart TV) tidak paham MPD. Akibatnya 50+
channel astatv ber-ClearKey hilang dari varian OTT padahal server astatv
menyediakan hasil repack HLS (``/api/h/<id>.m3u8``) tanpa enkripsi.

Script ini menjembatani keduanya:

* hanya channel ``type=dash`` + ``drm=clearkey`` (Widevine tidak bisa direpack),
* hanya channel yang memang sudah ada di ``dhanytv.m3u`` (tidak menambah katalog),
* URL ditulis ke endpoint repack, penanda ``manifest_type=mpd`` dibuang,
* blok duplikat tidak ditambahkan dua kali.

Urutan pemakaian: setelah ``cleanup_playlist.py --ott-output``, sebelum sort.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import urllib.request

UA = ('Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 '
      '(KHTML, like Gecko) Chrome/122.0 Safari/537.36')
BASE = 'https://astatv.karaa.web.id'
DASH_PROP_RE = re.compile(r'^#KODIPROP:.*manifest_type=(?:mpd|dash)\s*$', re.I)


def fetch(url: str, timeout: int = 60) -> str:
    req = urllib.request.Request(url, headers={'User-Agent': UA})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read().decode('utf-8', 'replace')


def norm(s: str) -> str:
    s = (s or '').lower()
    # buang "(2)", "(720p)", "(Vision+)" supaya tidak bertabrakan dengan
    # penamaan fallback "Nama (2)" yang dibuat sort_channels.py.
    s = re.sub(r'\([^)]*\)', ' ', s)
    s = re.sub(r'\b(fhd|uhd|hd|sd|4k|8k|hevc|h265|alt|backup|mirror)\b', ' ', s)
    return re.sub(r'[^a-z0-9]+', '', s)


def split_blocks(text: str) -> tuple[str, list[list[str]]]:
    """Header + blok utuh; direktif di ATAS #EXTINF ikut ke entri berikutnya."""
    header: list[str] = []
    blocks: list[list[str]] = []
    cur: list[str] = []
    lead: list[str] = []

    def flush() -> None:
        nonlocal cur
        if any(line.startswith('#EXTINF') for line in cur):
            blocks.append(list(cur))
        cur = []

    for line in text.splitlines():
        if line.startswith('#EXTM3U') and not cur and not lead:
            header.append(line)
            continue
        if line.startswith('#EXTINF'):
            flush()
            cur = lead + [line]
            lead = []
        elif not line.strip():
            flush()
        elif cur and block_url(cur):
            flush()
            lead.append(line)
        elif cur:
            cur.append(line)
        else:
            lead.append(line)
    flush()
    return '\n'.join(header), blocks


def block_url(block: list[str]) -> str:
    for line in block:
        s = line.strip()
        if s and not s.startswith('#'):
            return s
    return ''


def extinf_of(block: list[str]) -> str:
    return next((l for l in block if l.startswith('#EXTINF')), '')


def block_id(block: list[str]) -> str:
    m = re.search(r'tvg-id="([^"]*)"', extinf_of(block))
    return m.group(1) if m else ''


def block_name(block: list[str]) -> str:
    return extinf_of(block).rsplit(',', 1)[-1].strip()


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument('--main', default='dhanytv.m3u')
    ap.add_argument('--ott', default='dhanytv-ott.m3u')
    ap.add_argument('--base', default=BASE)
    ap.add_argument('--write', action='store_true')
    ap.add_argument('--report', help='file json ringkasan')
    a = ap.parse_args()

    try:
        main_text = open(a.main, encoding='utf-8', errors='replace').read()
        ott_text = open(a.ott, encoding='utf-8', errors='replace').read()
    except FileNotFoundError as e:
        print(f'WARN: {e} — lewati astatv OTT', file=sys.stderr)
        return 0

    try:
        payload = json.loads(fetch(a.base + '/api/channels?all=1'))
        channels = payload['channels'] if isinstance(payload, dict) else payload
    except Exception as e:  # noqa: BLE001
        print(f'WARN: astatv tidak bisa dihubungi ({e}) — lewati astatv OTT', file=sys.stderr)
        return 0

    _, main_blocks = split_blocks(main_text)
    header, ott_blocks = split_blocks(ott_text)

    main_by_id = {block_id(b): b for b in main_blocks if block_id(b)}
    main_by_name = {norm(block_name(b)): b for b in main_blocks}
    ott_ids = {block_id(b) for b in ott_blocks}
    ott_names = {norm(block_name(b)) for b in ott_blocks}

    added, skipped = [], 0
    for c in channels:
        cid = str(c.get('id') or '')
        if not cid:
            continue
        if (c.get('type') or '').lower() != 'dash':
            continue
        if (c.get('drm') or '').lower() != 'clearkey':
            continue
        hls = c.get('hls') or f'{a.base}/api/h/{cid}.m3u8'
        if not hls:
            continue
        src = main_by_id.get(cid) or main_by_name.get(norm(c.get('name') or ''))
        if src is None:
            skipped += 1
            continue
        if cid in ott_ids or norm(block_name(src)) in ott_names:
            skipped += 1
            continue
        block = [line for line in src if not DASH_PROP_RE.match(line.strip())]
        replaced = False
        for i, line in enumerate(block):
            s = line.strip()
            if s and not s.startswith('#'):
                block[i] = hls
                replaced = True
                break
        if not replaced:
            block.append(hls)
        ott_blocks.append(block)
        ott_ids.add(cid)
        ott_names.add(norm(block_name(src)))
        added.append({'id': cid, 'name': c.get('name'), 'url': hls})

    if a.write:
        body = '\n'.join('\n'.join(b) for b in ott_blocks)
        head = header.rstrip('\n') + '\n' if header.strip() else ''
        open(a.ott, 'w', encoding='utf-8').write(head + body + '\n')

    print(f'astatv OTT: {len(added)} channel DASH/ClearKey ditambahkan sebagai HLS '
          f'({skipped} dilewati)')
    for x in added[:10]:
        print(f'    + {x["name"][:32]:34} {x["id"]}')
    if a.report:
        json.dump({'added': added, 'skipped': skipped}, open(a.report, 'w'),
                  ensure_ascii=False, indent=1)
    return 0


if __name__ == '__main__':
    sys.exit(main())
