#!/usr/bin/env python3
"""Urutkan playlist dhanytv: kanal paling sering ditonton di atas, fallback menempel.

Aturan
------
1. Identitas kanal = nama yang dinormalisasi (tag kualitas, penanda sumber, dan
   akhiran fallback dibuang). "SCTV HD" dan "SCTV (V+)" adalah kanal yang sama.
2. Blok kanal diurutkan menurut peringkat popularitas (`popularity.json`).
   Kanal yang tidak terdaftar menyusul, diurutkan per grup lalu alfabetis.
3. Semua entri satu kanal berdiri berurutan: entri pertama = sumber utama,
   berikutnya diberi akhiran " (2)", " (3)", ... supaya fallback gampang dicari.
4. Entri dipindah sebagai BUNDEL UTUH — semua baris # (EXTVLCOPT, KODIPROP,
   license_key) tetap pada posisi aslinya, baik sebelum maupun sesudah #EXTINF,
   dan URL tidak pernah lepas dari induknya. Ini wajib: repo menaruh 88 baris
   properti SEBELUM #EXTINF, dan memisahkannya membuat ClearKey mati.
5. Idempoten: dijalankan dua kali hasilnya sama.

Pemakaian
---------
    python3 sort_channels.py dhanytv.m3u --apply
    python3 sort_channels.py dhanytv.m3u --check          # exit 1 kalau belum urut
    python3 sort_channels.py dhanytv.m3u --verify-against dhanytv.m3u.bak
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import unicodedata
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
POPULARITY_PATH = HERE / "popularity.json"

# Urutan grup untuk kanal yang tidak ada di tabel popularitas.
GROUP_ORDER = [
    "Indonesia Channels", "Local Channels", "TVRI", "WorldCup 2026", "Sports",
    "Premium Movies", "Movies", "Kids", "Entertainment", "News", "Documentary",
    "Religious", "Music", "Lifestyle", "International",
]

_RE_GROUP = re.compile(r'group-title="([^"]*)"')
_RE_TVGID = re.compile(r'tvg-id="([^"]*)"')
_RE_FALLBACK = re.compile(r"\s*\((\d+)\)\s*$")

# Penanda sumber/varian yang bukan bagian dari identitas kanal.
# CATATAN: [CH1] sengaja TIDAK dibuang — itu kanal berbeda, bukan fallback.
_SOURCE_TAGS = re.compile(
    r"\s*[\(\[]\s*(?:v\+|vs|vd|iht|dens|vision\+?|astatv|alt|backup|bk|feed|"
    r"mirror|mir|src|source|sumber|geo-?blocked|geo|dash|hls|hls2|hls3|"
    r"multi|m3u8|mpd|vidio|viu|wetv|iqiyi|transvision|firstmedia|indihome|"
    r"biznet|myrepublic|oxygen|nex|balifibre|kabelvision|iptv|ott|cdn|"
    r"channel\s*feed|channelfeed)\s*[\)\]]",
    re.I,
)
_QUALITY = re.compile(
    r"\s*[\(\[]?\b(?:4k|uhd|fhd|full\s*hd|hd|sd|hevc|h\.?26[45]|avc|"
    r"1080[pi]|720[pi]|576[pi]|480[pi]|360[pi]|240[pi])\b[\)\]]?",
    re.I,
)
_EDGE = re.compile(r"^[\s\-–—|:•]+|[\s\-–—|:•]+$")


def strip_fallback(name: str) -> str:
    return _RE_FALLBACK.sub("", name).strip()


def norm_key(name: str) -> str:
    """Kunci identitas kanal: buang kualitas, penanda sumber, akhiran fallback."""
    s = unicodedata.normalize("NFKC", strip_fallback(name))
    s = _SOURCE_TAGS.sub(" ", s)
    s = _QUALITY.sub(" ", s)
    s = s.replace("&", " and ")
    s = re.sub(r"[^0-9A-Za-z]+", " ", s)
    s = _EDGE.sub("", s)
    return " ".join(s.split()).lower()


def clean_display(name: str) -> str:
    """Nama tampilan minimal: buang tag kualitas/penanda sumber, rapikan spasi."""
    s = strip_fallback(name)
    s = _SOURCE_TAGS.sub(" ", s)
    s = _QUALITY.sub(" ", s)
    s = re.sub(r"[\(\[]\s*[\)\]]", " ", s)
    s = " ".join(s.split())
    return s.strip(" -–—|:•")


def channel_name(extinf: str) -> str:
    """Nama kanal = teks setelah koma pertama DI LUAR tanda kutip."""
    in_q = False
    for i, ch in enumerate(extinf):
        if ch == '"':
            in_q = not in_q
        elif ch == "," and not in_q:
            return extinf[i + 1:].strip()
    return ""


def _strip_name(extinf: str) -> str:
    in_q = False
    for i, ch in enumerate(extinf):
        if ch == '"':
            in_q = not in_q
        elif ch == "," and not in_q:
            return extinf[:i]
    return extinf


# ------------------------------------------------------------------ playlist io
class Entry:
    """Satu bundel baris: properti + #EXTINF + URL, urutan internal dijaga."""

    __slots__ = ("lines", "extinf_at", "extinf", "url", "name", "group",
                 "tvg_id", "key", "pos")

    def __init__(self, lines: list[str], pos: int):
        self.lines = list(lines)
        self.pos = pos
        self.extinf_at = next(i for i, l in enumerate(self.lines)
                              if l.startswith("#EXTINF"))
        self.extinf = self.lines[self.extinf_at]
        self.url = next((l.strip() for l in reversed(self.lines)
                         if l.strip() and not l.startswith("#")), "")
        self.name = channel_name(self.extinf)
        m = _RE_GROUP.search(self.extinf)
        self.group = m.group(1) if m else ""
        m = _RE_TVGID.search(self.extinf)
        self.tvg_id = m.group(1) if m else ""
        self.key = norm_key(self.name)

    def rename(self, new_name: str) -> None:
        self.lines[self.extinf_at] = _rename(self.extinf, new_name)
        self.extinf = self.lines[self.extinf_at]
        self.name = new_name

    def body(self) -> tuple[str, ...]:
        """Bundel tanpa nama kanal — dipakai untuk uji invarian."""
        lines = list(self.lines)
        lines[self.extinf_at] = _strip_name(self.extinf)
        return tuple(lines)


def _rename(extinf: str, new_name: str) -> str:
    in_q = False
    for i, ch in enumerate(extinf):
        if ch == '"':
            in_q = not in_q
        elif ch == "," and not in_q:
            return f"{extinf[:i + 1]}{new_name}"
    return f"{extinf},{new_name}"


def read_playlist(path: Path) -> tuple[str, list[Entry], bool]:
    """Baca playlist; blok dipisah baris kosong agar properti tidak tercerai."""
    text = path.read_text(encoding="utf-8", errors="replace")
    lines = text.splitlines()
    header = ""
    header_at = 0
    for i, line in enumerate(lines):
        if line.startswith("#EXTM3U"):
            header = line
            header_at = i
            break

    blocks: list[list[str]] = []
    current: list[str] = []
    for line in lines[header_at + 1:]:
        if line.strip() == "":
            if current:
                blocks.append(current)
                current = []
            continue
        current.append(line.rstrip())
    if current:
        blocks.append(current)

    entries = [Entry(b, 0) for b in blocks if any(l.startswith("#EXTINF") for l in b)]
    for n, e in enumerate(entries):
        e.pos = n
    # Entri tanpa EXTINF (komentar pemisah) membuat jumlah blok > entri.
    blank_between = len(entries) < len(blocks)
    return header, entries, blank_between


def render_playlist(header: str, entries: list[Entry], blank_between: bool) -> str:
    out: list[str] = [header, ""]
    for n, e in enumerate(entries):
        out.extend(e.lines)
        if blank_between or n + 1 < len(entries):
            out.append("")
    while out and out[-1] == "":
        out.pop()
    return "\n".join(out) + "\n"


# -------------------------------------------------------------------- ranking
def load_popularity(path: Path) -> tuple[dict[str, tuple[int, int]], dict[str, int]]:
    rank: dict[str, tuple[int, int]] = {}
    labels: dict[str, int] = {}
    if not path.exists():
        return rank, {}
    data = json.loads(path.read_text(encoding="utf-8"))
    for t in data.get("tiers", []):
        tier = int(t["tier"])
        labels[str(t.get("label", tier))] = tier
        for idx, name in enumerate(t.get("kanal", [])):
            k = norm_key(name)
            if k and k not in rank:
                rank[k] = (tier, idx)
    return rank, labels


def group_rank(group: str) -> tuple[int, int, str]:
    try:
        return (0, GROUP_ORDER.index(group), "")
    except ValueError:
        return (1, 999, group.lower())


def build_blocks(entries: list[Entry]) -> list[list[Entry]]:
    order: list[str] = []
    blocks: dict[str, list[Entry]] = {}
    for e in entries:
        if e.key not in blocks:
            blocks[e.key] = []
            order.append(e.key)
        blocks[e.key].append(e)
    return [blocks[k] for k in order]


def sort_blocks(blocks: list[list[Entry]], rank: dict[str, tuple[int, int]]
                ) -> list[list[Entry]]:
    def block_rank(b: list[Entry]) -> tuple:
        head = b[0]
        if head.key in rank:
            tier, idx = rank[head.key]
            return (0, tier, idx, "", "")
        return (1,) + group_rank(head.group) + (head.name.lower(),)

    return sorted(blocks, key=block_rank)


def label_fallbacks(blocks: list[list[Entry]]) -> None:
    used = {strip_fallback(e.name).lower() for b in blocks for e in b}
    for block in blocks:
        for n, e in enumerate(block):
            if n == 0:
                continue  # sumber utama: nama tidak diubah, favorit user aman
            base = clean_display(e.name) or strip_fallback(e.name)
            candidate = f"{base} ({n + 1})"
            bump = n + 1
            while candidate.lower() in used:
                bump += 1
                candidate = f"{base} ({bump})"
            used.add(candidate.lower())
            e.rename(candidate)


# ----------------------------------------------------------------- validation
def invariants(entries: list[Entry]) -> dict:
    return {
        "count": len(entries),
        "urls": Counter(e.url for e in entries if e.url),
        "bodies": Counter(e.body() for e in entries),
        "tvg_ids": Counter(e.tvg_id for e in entries),
        "groups": Counter(e.group for e in entries),
        "names_unique": len({e.name for e in entries}) == len(entries),
        "license_lines": sum(1 for e in entries for l in e.lines if "license_key=" in l),
        "prop_lines": sum(1 for e in entries for l in e.lines if l.startswith("#")),
    }


def compare(before: dict, after: dict) -> list[str]:
    problems: list[str] = []
    for field in ("count", "urls", "bodies", "tvg_ids", "groups",
                  "license_lines", "prop_lines"):
        if before[field] != after[field]:
            problems.append(f"{field} berubah ({before[field]} -> {after[field]})")
    if not after["names_unique"]:
        problems.append("nama kanal tidak unik setelah pengurutan")
    return problems


def split_keys(entries: list[Entry]) -> list[str]:
    """Kunci kanal yang muncul lagi setelah diselingi kanal lain (urutan file)."""
    seen: set[str] = set()
    split: list[str] = []
    prev = None
    for e in entries:
        if e.key != prev:
            if e.key in seen and e.key not in split:
                split.append(e.key)
            seen.add(e.key)
            prev = e.key
    return split


def check_sorted(blocks: list[list[Entry]], rank: dict[str, tuple[int, int]],
                 entries: list[Entry] | None = None) -> list[str]:
    problems: list[str] = []
    keys = [b[0].key for b in blocks]
    # build_blocks() mengelompokkan per kunci di seluruh file, jadi
    # keterpisahan harus diperiksa dari urutan entri asli.
    split = split_keys(entries if entries is not None else [e for b in blocks for e in b])
    if split:
        problems.append("blok kanal tidak bersebelahan (fallback terpisah): "
                        + ", ".join(split[:10]))
    expected = sort_blocks(blocks, rank)
    if [b[0].key for b in expected] != keys:
        problems.append("urutan blok tidak sesuai peringkat popularitas")
    for b in blocks:
        for n, e in enumerate(b):
            if n and not _RE_FALLBACK.search(e.name):
                problems.append(f"fallback tanpa nomor: {e.name}")
                break
    return problems


# ----------------------------------------------------------------------- main
def main() -> int:
    ap = argparse.ArgumentParser(description="Urutkan playlist dhanytv per popularitas")
    ap.add_argument("playlist")
    ap.add_argument("--apply", action="store_true", help="tulis hasil ke file")
    ap.add_argument("--output", help="tulis ke file lain")
    ap.add_argument("--check", action="store_true", help="exit 1 kalau belum urut")
    ap.add_argument("--verify-against", help="bandingkan invarian dengan file asli")
    ap.add_argument("--popularity", default=str(POPULARITY_PATH))
    ap.add_argument("--report", help="simpan ringkasan JSON")
    args = ap.parse_args()

    src = Path(args.playlist)
    header, entries, blank_between = read_playlist(src)
    if not entries:
        print(f"ERROR: tidak ada entri di {src}", file=sys.stderr)
        return 2

    rank, _tier_labels = load_popularity(Path(args.popularity))
    before_inv = invariants(entries)
    raw_blocks = build_blocks(entries)

    blocks = sort_blocks(raw_blocks, rank)
    label_fallbacks(blocks)
    ordered = [e for b in blocks for e in b]

    after_inv = invariants(ordered)
    problems = compare(before_inv, after_inv)

    if args.verify_against:
        _, ref_entries, _ = read_playlist(Path(args.verify_against))
        problems += [f"beda dengan {args.verify_against}: {p}"
                     for p in compare(invariants(ref_entries), after_inv)]

    if args.check:
        # Periksa urutan file MASUKAN, bukan hasil yang baru diurutkan.
        problems += check_sorted(raw_blocks, rank, entries)

    stacks = [b for b in blocks if len(b) > 1]
    report = {
        "entri": len(ordered),
        "kanal_unik": len(blocks),
        "kanal_dengan_fallback": len(stacks),
        "fallback_terbanyak": [[b[0].name, len(b)]
                               for b in sorted(stacks, key=lambda b: -len(b))[:12]],
        "tier_terpakai": len({t for t, _ in rank.values()}),
        "kanal_dikenal_tabel": sum(1 for b in blocks if b[0].key in rank),
        "license_lines": after_inv["license_lines"],
        "prop_lines": after_inv["prop_lines"],
        "top25": [b[0].name for b in blocks[:25]],
        "masalah": problems,
    }

    print(json.dumps({k: report[k] for k in
                      ("entri", "kanal_unik", "kanal_dengan_fallback",
                       "kanal_dikenal_tabel", "tier_terpakai",
                       "license_lines", "prop_lines")},
                     indent=1, ensure_ascii=False))
    for name, n in report["fallback_terbanyak"]:
        print(f"  fallback: {name} — {n} sumber")

    if problems:
        for p in problems:
            print(f"MASALAH: {p}", file=sys.stderr)
        return 1

    text = render_playlist(header, ordered, blank_between)
    if args.output:
        Path(args.output).write_text(text, encoding="utf-8")
        print(f"ditulis: {args.output} ({len(text.encode())} bytes)")
    elif args.apply:
        src.write_text(text, encoding="utf-8")
        print(f"ditulis: {src} ({len(text.encode())} bytes)")
    else:
        print("DRY-RUN — pakai --apply atau --output")

    if args.report:
        Path(args.report).write_text(json.dumps(report, indent=1, ensure_ascii=False),
                                     encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
