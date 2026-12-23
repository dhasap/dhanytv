#!/usr/bin/env python3
"""Merge channel dari astatv ke playlist dhanytv.

Sumber: https://astatv.karaa.web.id (host lama astatv-api.pages.dev sudah mati).

Sejak API v2 katalog membawa metadata yang tidak ada di versi lama:

  type   hls | dash
  drm    "" | clearkey | widevine
  hls    URL hasil repack DASH/ClearKey menjadi HLS (mis. /api/h/4641.m3u8)
  route  server | client (client = sumber butuh IP penonton, /api/s 302)

Aturan yang dipakai di sini:

* Channel Widevine TIDAK PERNAH ditambahkan / dipakai sebagai pengganti,
  karena tidak bisa diputar tanpa lisensi resmi (drm_only di /api/health).
* Channel DASH ditulis dengan ``#KODIPROP:inputstream.adaptive.manifest_type=mpd``
  supaya Kodi/VLC/OTT Navigator tidak menebak HLS dari akhiran ``.m3u8``.
* Baris lama (``#EXTVLCOPT`` / ``#KODIPROP`` / ``#EXTHTTP``) dipertahankan apa
  adanya. Versi sebelumnya membangun ulang playlist dari pasangan
  attr+URL saja sehingga seluruh header per-channel hilang — channel DensTV,
  Vidio, dan ClearKey ikut rusak setiap kali merge jalan.

Aman: tidak menghapus channel, hanya menambah yang belum ada dan (opsional)
mengganti URL mati. ``--prune-unplayable`` membuang baris astatv ber-DRM
Widevine yang sudah terlanjur masuk playlist lama.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import urllib.request
from pathlib import Path

UA = ('Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 '
      '(KHTML, like Gecko) Chrome/122.0 Safari/537.36')

# Host astatv yang dikenal. Yang pertama = sumber aktif, sisanya host lama
# yang baris-barisnya di playlist masih harus dianggap "sudah dari astatv".
AST_HOSTS = ('astatv.karaa.web.id', 'astatv-api.pages.dev', 'astatv.pages.dev')
AST_DEFAULT_BASE = 'https://' + AST_HOSTS[0]
DASH_PROP = '#KODIPROP:inputstream.adaptive.manifest_type=mpd'

GROUP_BY_CAT = {
    'Sports': 'Sports Channels',
    'News': 'News Channel',
    'Kids': 'Kids',
    'Movies': 'Movies',
    'Entertainment': 'Entertainment',
    'Music': 'Music',
}
REGION_GROUP = {
    'ID': 'Indonesia Channels',
    'MY': 'Malaysia',
    'SG': 'Singapore',
    'SP': 'Sports',
    'BR': 'Brazil',
    'RI': 'TVRI',
}


def is_astatv_url(url: str) -> bool:
    return any(h in (url or '') for h in AST_HOSTS)


def astatv_id(url: str) -> str:
    m = re.search(r'/api/(?:s|h)/(\d+)\.m3u8', url or '')
    return m.group(1) if m else ''


def fetch(url, timeout=60):
    req = urllib.request.Request(url, headers={'User-Agent': UA})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read().decode('utf-8', 'replace')


def norm(s):
    s = (s or '').lower()
    s = re.sub(r'\b(fhd|uhd|hd|sd|4k|8k|hevc|h265)\b', ' ', s)
    s = re.sub(r'[^a-z0-9]+', '', s)
    return s


def esc(s):
    return (s.replace('&', '&amp;').replace('"', '&quot;')
             .replace('<', '&lt;').replace('>', '&gt;'))


def split_blocks(text: str) -> tuple[str, list[list[str]]]:
    """Header + blok utuh; direktif di ATAS #EXTINF ikut ke entri berikutnya."""
    header: list[str] = []
    blocks: list[list[str]] = []
    cur: list[str] = []
    lead: list[str] = []

    def flush():
        nonlocal cur
        if any(l.startswith('#EXTINF') for l in cur):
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


def set_block_url(block: list[str], url: str) -> None:
    for i, line in enumerate(block):
        s = line.strip()
        if s and not s.startswith('#'):
            block[i] = url
            return
    block.append(url)


def extinf_of(block: list[str]) -> str:
    return next((l for l in block if l.startswith('#EXTINF')), '')


def block_meta(block: list[str]) -> dict:
    attr = extinf_of(block)
    url = block_url(block)
    return {
        'attr': attr,
        'url': url,
        'name': attr.rsplit(',', 1)[-1].strip(),
        'id': (re.search(r'tvg-id="([^"]*)"', attr) or [None, ''])[1],
        'logo': (re.search(r'tvg-logo="([^"]*)"', attr) or [None, ''])[1],
        'group': (re.search(r'group-title="([^"]*)"', attr) or [None, ''])[1],
    }


def has_prop(block: list[str], needle: str) -> bool:
    return any(needle in line for line in block)


def pruned_unplayable(block: list[str], wide_ids: set[str]) -> bool:
    """True bila blok ini baris astatv yang hanya bisa diputar lewat Widevine."""
    ident = astatv_id(block_url(block))
    return bool(ident) and ident in wide_ids


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('playlist')
    ap.add_argument('--base', default=AST_DEFAULT_BASE)
    ap.add_argument('--snapshot',
                    help='JSON lokal berisi channel astatv (update-script/astatv_sources.json). '
                         'Dipakai BILA ADA, tanpa jaringan ke domain astatv yang diblokir.')
    ap.add_argument('--dead-json', help='hasil tes: [{id,name,st,url}] — ganti yang mati')
    ap.add_argument('--replace-hosts', default='mncmedia.malingtv.workers.dev,proxy-v.rctiplus.id')
    ap.add_argument('--report', help='tulis ringkasan ke file json')
    ap.add_argument('--dry-run', action='store_true')
    ap.add_argument('--prefer-astatv', action='store_true',
                    help='selalu pakai URL astatv untuk channel yang cocok (bukan hanya yang mati)')
    ap.add_argument('--keep-dupes', action='store_true',
                    help='jangan dedupe nama (default: dedupe, prioritaskan astatv)')
    ap.add_argument('--add-regions', default='*',
                    help='region astatv yang boleh DITAMBAH (koma) atau * untuk semua')
    ap.add_argument('--add-cats', default='*',
                    help='kategori astatv yang boleh DITAMBAH (koma) atau * untuk semua')
    ap.add_argument('--min-status', default='verified', choices=['verified', 'alive', 'all'],
                    help='kualitas minimum channel astatv yang dipakai (default: verified)')
    ap.add_argument('--prune-unplayable', action='store_true',
                    help='buang baris astatv Widevine-only yang sudah ada di playlist')
    ap.add_argument('--no-add', action='store_true', help='hanya ganti, tidak menambah channel baru')
    a = ap.parse_args()

    text = open(a.playlist, encoding='utf-8', errors='replace').read()
    header_text, blocks = split_blocks(text)

    if a.snapshot:
        raw = json.loads(Path(a.snapshot).read_text(encoding='utf-8'))
        chans = raw['channels'] if isinstance(raw, dict) and 'channels' in raw else raw
        for c in chans:
            c.setdefault('name', str(c.get('id') or ''))
            c.setdefault('category', c.get('cat') or '')
            c.setdefault('region_name', c.get('region_name') or '')
            c.setdefault('logo', c.get('logo') or '')
            c.setdefault('stream', c.get('url') or '')
            if not c.get('type'):
                c['type'] = 'dash' if str(c.get('url') or '').lower().endswith('.mpd') else 'hls'
            c.setdefault('stream', c.get('url') or '')
            # Widevine hanya bisa diputar bila ada kunci ClearKey penggantinya.
            if (c.get('drmType') or '').lower() == 'widevine' and not (c.get('kid') and c.get('key')):
                c['drm'] = 'widevine'
            elif c.get('kid') and c.get('key'):
                c['drm'] = 'clearkey'
            else:
                c['drm'] = ''
        print(f'sumber: snapshot lokal {a.snapshot} ({len(chans)} channel) — tanpa jaringan astatv')
    else:
        try:
            payload = json.loads(fetch(a.base + '/api/channels?all=1'))
            chans = payload['channels'] if isinstance(payload, dict) else payload
        except Exception as e:
            print(f'WARN: astatv tidak bisa dihubungi ({e}) — lewati merge', file=sys.stderr)
            return 0

    wide_ids = {str(c['id']) for c in chans if (c.get('drm') or '').lower() == 'widevine'}

    for c in chans:
        if not c.get('stream') and not a.snapshot:
            c['stream'] = f"{a.base}/api/s/{c['id']}.m3u8"
        if not c.get('hls') and (c.get('type') or '').lower() == 'dash':
            c['hls'] = f"{a.base}/api/h/{c['id']}.m3u8"

    if a.min_status == 'all':
        ast = list(chans)
    elif a.min_status == 'alive':
        ast = [c for c in chans if c.get('verified') or c.get('alive')]
    else:
        ast = [c for c in chans if c.get('verified')]

    # Widevine-only tidak bisa diputar tanpa lisensi resmi. Jangan pernah
    # dipakai sebagai pengganti atau tambahan.
    ast = [c for c in ast if (c.get('drm') or '').lower() != 'widevine' and c.get('stream')]

    by_key = {}
    for c in ast:
        by_key.setdefault(norm(c['name']), c)

    dead_keys = set()
    dead_urls = set()
    if a.dead_json:
        for r in json.load(open(a.dead_json)):
            if str(r.get('st', '')).startswith('ok'):
                continue
            dead_keys.add(str(r.get('id') or ''))
            dead_keys.add(norm(r.get('name') or ''))
            # Kunci kosong (id/nama hilang) tidak boleh menandai semua entri
            # tanpa tvg-id / bernama non-latin sebagai mati.
            dead_keys.discard('')
            if r.get('url'):
                dead_urls.add(r['url'].strip())

    replace_hosts = [h.strip() for h in a.replace_hosts.split(',') if h.strip()]
    add_regions = {x.strip() for x in a.add_regions.split(',') if x.strip()}
    add_cats = {x.strip() for x in a.add_cats.split(',') if x.strip()}

    if a.prune_unplayable:
        before = len(blocks)
        blocks = [b for b in blocks if not pruned_unplayable(b, wide_ids)]
        removed = before - len(blocks)
        if removed:
            print(f'  buang Widevine-only: {removed} entri')

    metas = [block_meta(b) for b in blocks]
    have_key = {}
    have_url = set()
    for m in metas:
        if norm(m['name']):
            have_key.setdefault(norm(m['name']), m)
        if m['id']:
            have_key.setdefault(norm(m['id']), m)
        have_url.add(m['url'])

    replaced, added, mapped = 0, [], []
    used = {m['url'] for m in metas}

    for block, m in zip(blocks, metas):
        # norm() bisa menghasilkan '' (nama non-latin, "4K UHD", tanpa tvg-id):
        # kunci kosong jangan dicocokkan ke channel astatv sembarang.
        cand = ((by_key.get(norm(m['name'])) if norm(m['name']) else None)
                or (by_key.get(norm(m['id'])) if norm(m['id']) else None))
        is_dead = (m['url'] in dead_urls or m['id'] in dead_keys
                   or norm(m['name']) in dead_keys
                   or any(h in m['url'] for h in replace_hosts))
        if not cand or not (a.prefer_astatv or is_dead):
            continue
        if is_astatv_url(m['url']):
            continue
        old = m['url']
        # DASH native (MPD) tetap dipakai untuk player yang paham DASH;
        # beri penanda supaya tidak ditebak sebagai HLS.
        if (cand.get('type') or '').lower() == 'dash' and not has_prop(block, 'manifest_type'):
            idx = next((i for i, l in enumerate(block) if l.strip() and not l.startswith('#')), len(block))
            block.insert(idx, DASH_PROP)
            if cand.get('kid') and cand.get('key'):
                block.insert(idx + 1, '#KODIPROP:inputstream.adaptive.license_type=org.w3.clearkey')
                block.insert(idx + 2,
                             f"#KODIPROP:inputstream.adaptive.license_key={cand['kid']}:{cand['key']}")
        if cand.get('ua') and not any('http-user-agent=' in l for l in block):
            idx = next((i for i, l in enumerate(block) if l.strip() and not l.startswith('#')), len(block))
            block.insert(idx, f"#EXTVLCOPT:http-user-agent={cand['ua']}")
        if cand.get('ref') and not any('http-referrer=' in l for l in block):
            idx = next((i for i, l in enumerate(block) if l.strip() and not l.startswith('#')), len(block))
            block.insert(idx, f"#EXTVLCOPT:http-referrer={cand['ref']}")
        set_block_url(block, cand['stream'])
        m['url'] = cand['stream']
        replaced += 1
        mapped.append({
            'name': m['name'], 'old': old, 'new': cand['stream'],
            'astatv_id': str(cand['id']), 'type': cand.get('type'),
            'drm': cand.get('drm') or '', 'hls': cand.get('hls') or '',
        })

    for c in ast:
        if a.no_add:
            continue
        k = norm(c['name'])
        if k in have_key or c['stream'] in used:
            continue
        if ('*' not in add_regions and c.get('region') not in add_regions
                and '*' not in add_cats and c.get('category') not in add_cats):
            continue
        grp = (REGION_GROUP.get(c.get('region', ''))
               or GROUP_BY_CAT.get(c.get('category', ''))
               or (c.get('region_name') or '') or 'Other')
        attr = (f'#EXTINF:-1 tvg-id="{esc(str(c["id"]))}" tvg-name="{esc(c["name"])}" '
                f'tvg-logo="{esc(c.get("logo") or "")}" group-title="{esc(grp)}",{esc(c["name"])}')
        block = [attr]
        if (c.get('type') or '').lower() == 'dash':
            block.append('#KODIPROP:inputstreamaddon=inputstream.adaptive')
            block.append(DASH_PROP)
            if c.get('kid') and c.get('key'):
                block.append('#KODIPROP:inputstream.adaptive.license_type=org.w3.clearkey')
                block.append(f"#KODIPROP:inputstream.adaptive.license_key={c['kid']}:{c['key']}")
        if c.get('ua'):
            block.append(f"#EXTVLCOPT:http-user-agent={c['ua']}")
        if c.get('ref'):
            block.append(f"#EXTVLCOPT:http-referrer={c['ref']}")
        block.append(c['stream'])
        blocks.append(block)
        used.add(c['stream'])
        added.append({
            'name': c['name'], 'id': str(c['id']), 'group': grp,
            'type': c.get('type'), 'drm': c.get('drm') or '', 'hls': c.get('hls') or '',
        })

    if not a.keep_dupes:
        seen_n, keep = {}, []
        for block in blocks:
            m = block_meta(block)
            k = norm(m['name'])
            if not k:
                # nama kosong setelah norm() bukan bukti duplikat
                keep.append(block)
                continue
            if k in seen_n:
                prev_idx = seen_n[k]
                prev_url = block_url(keep[prev_idx])
                if is_astatv_url(m['url']) and not is_astatv_url(prev_url):
                    keep[prev_idx] = block
                continue
            seen_n[k] = len(keep)
            keep.append(block)
        dropped = len(blocks) - len(keep)
        if dropped:
            print(f'  dedupe nama: {dropped} entri dibuang')
        blocks = keep

    body = '\n'.join('\n'.join(b) for b in blocks)
    new_text = (header_text.rstrip('\n') + '\n' if header_text.strip() else '') + body + '\n'

    if not a.dry_run:
        open(a.playlist, 'w', encoding='utf-8').write(new_text)

    print(f'astatv: {len(ast)} channel terverifikasi sumber '
          f'({sum(1 for c in ast if (c.get("type") or "") == "dash")} DASH, '
          f'{len(wide_ids)} Widevine dikecualikan)')
    print(f'  diganti: {replaced} | ditambah: {len(added)} | total hasil: {len(blocks)}')
    for x in mapped[:12]:
        print(f'    GANTI {x["name"][:30]:32} -> astatv/{x["astatv_id"]} [{x["type"]}/{x["drm"] or "-"}]')
    for x in added[:12]:
        print(f'    TAMBAH {x["name"][:30]:32} [{x["group"]}]')
    if a.report:
        json.dump({
            'replaced': mapped, 'added': added, 'total': len(blocks),
            'astatv_total': len(ast), 'widevine_excluded': len(wide_ids),
        }, open(a.report, 'w'), ensure_ascii=False, indent=1)
    return 0


if __name__ == '__main__':
    sys.exit(main())
