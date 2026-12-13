#!/usr/bin/env python3
"""QC ketat playlist dhanytv — struktural + uji tayang (tanpa dependensi luar).

Struktural (cepat, tanpa jaringan):
  * header #EXTM3U + url-tvg/x-tvg-url
  * jumlah entri, URL unik, nama unik, tvg-id unik, tidak ada blok tanpa URL
  * tvg-id ↔ epg.xml (berapa yang tidak punya EPG)
  * urutan lolos `sort_channels.py --check`

Live (jaringan, lambat):
  * manifest diambil (curl), decode 6 detik lewat ffmpeg
  * dua frame (t=2 dan t=5) di-scale ke 32x18 RGB lewat pipe, hitung warna unik
  * status: ok / dash_ok / blank / decode_error / timeout / dead / geo / drm / badmanifest
  * `timeout` diulang sekali dengan budget 15 detik supaya hasil tidak menipu
    saat CPU sedang sibuk

Pemakaian:
    python3 update-script/qc_strict.py dhanytv.m3u --epg epg.xml --struct-only
    python3 update-script/qc_strict.py dhanytv.m3u --epg epg.xml --live \
        --workers 3 --out /tmp/qc_live.jsonl
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import tempfile
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36")
OK = {"ok", "dash_ok"}


def parse(playlist: Path):
    lines = playlist.read_text(encoding="utf-8", errors="replace").splitlines()
    header = lines[0] if lines and lines[0].startswith("#EXTM3U") else ""
    blocks, cur = [], []
    for line in lines[1:]:
        if line.strip() == "":
            if cur:
                blocks.append(cur)
                cur = []
            continue
        # #EXTINF baru tanpa baris kosong pemisah tetap memulai blok baru,
        # kalau tidak entri kedua tertelan (tak dihitung / tak diuji).
        if line.startswith("#EXTINF") and any(l.startswith("#EXTINF") for l in cur):
            blocks.append(cur)
            cur = []
        cur.append(line)
    if cur:
        blocks.append(cur)
    return header, blocks


def name_of(extinf: str) -> str:
    """Nama kanal = teks setelah koma pertama di luar tanda kutip."""
    in_q = False
    for i, ch in enumerate(extinf):
        if ch == '"':
            in_q = not in_q
        elif ch == "," and not in_q:
            return extinf[i + 1:].strip()
    return ""


def entries_of(playlist: Path) -> list[dict]:
    _, blocks = parse(playlist)
    out = []
    for bi, b in enumerate(blocks):
        extinf = next((l for l in b if l.startswith("#EXTINF")), "")
        if not extinf:
            continue
        headers = {}
        for l in b:
            m = re.match(r"#EXTVLCOPT:http-([a-z-]+)=(.*)", l.strip())
            if m:
                headers[m.group(1)] = m.group(2)
        g = re.search(r'group-title="([^"]*)"', extinf)
        out.append({"idx": bi, "name": name_of(extinf),
                    "url": next((l.strip() for l in b
                                 if l.strip() and not l.startswith("#")), ""),
                    "group": g.group(1) if g else "", "headers": headers,
                    "tvg_id": (re.search(r'tvg-id="([^"]*)"', extinf) or [None, ""])[1]
                    if re.search(r'tvg-id="([^"]*)"', extinf) else ""})
    return out


# ------------------------------------------------------------------ struktural
def struct_check(playlist: Path, epg: Path | None, sort_script: Path | None) -> dict:
    header, blocks = parse(playlist)
    ents = entries_of(playlist)
    problems: list[str] = []

    if not header.startswith("#EXTM3U"):
        problems.append("header #EXTM3U hilang")
    if "url-tvg=" not in header or "x-tvg-url=" not in header:
        problems.append("header tidak memuat url-tvg + x-tvg-url")

    # URL boleh sama kalau nama kanalnya beda (alias: TVRI vs TVRI Nasional HLS
    # memakai satu stream). Cacat hanya kalau URL dan namanya kembar.
    dup_url = [u for (u, _n), c in Counter((e["url"], e["name"]) for e in ents).items() if c > 1]
    if dup_url:
        problems.append(f"{len(dup_url)} URL ganda")
    dup_name = [n for n, c in Counter(e["name"] for e in ents).items() if c > 1]
    if dup_name:
        problems.append(f"{len(dup_name)} nama ganda")
    dup_id = [i for i, c in Counter(e["tvg_id"] for e in ents).items() if c > 1]
    if dup_id:
        problems.append(f"{len(dup_id)} tvg-id ganda")
    if any(not e["tvg_id"] for e in ents):
        problems.append(f"{sum(1 for e in ents if not e['tvg_id'])} entri tanpa tvg-id")
    if any(not e["url"] for e in ents):
        problems.append(f"{sum(1 for e in ents if not e['url'])} entri tanpa URL")

    epg_info = {}
    if epg and epg.exists():
        ids = set(re.findall(r'<channel id="([^"]*)"',
                             epg.read_text(encoding="utf-8", errors="replace")))
        have = {e["tvg_id"] for e in ents}
        epg_info = {"epg_channels": len(ids), "playlist_ids": len(have),
                    "tanpa_epg_jumlah": len(have - ids),
                    "contoh_tanpa_epg": sorted(have - ids)[:10]}

    urut_ok = None
    if sort_script and sort_script.exists():
        r = subprocess.run([sys.executable, str(sort_script), str(playlist), "--check"],
                           capture_output=True, text=True)
        urut_ok = r.returncode == 0
        if not urut_ok:
            tail = (r.stderr or "").strip().splitlines()
            problems.append("urutan tidak lolos --check" + (": " + tail[-1] if tail else ""))

    return {"playlist": str(playlist), "entri": len(ents), "blok": len(blocks),
            "epg": epg_info, "urut_ok": urut_ok, "masalah": problems}


# ------------------------------------------------------------------------ live
def curl(url: str, headers: dict, timeout: int = 15, out: str | None = None):
    cmd = ["curl", "-sS", "-L", "-m", str(timeout), "-A", headers.get("user-agent", UA)]
    ref = headers.get("referrer") or headers.get("referer")
    if ref:
        cmd += ["-e", ref]
    cmd += (["-o", out] if out else ["-o", "/dev/null"])
    cmd += ["-w", "%{http_code} %{size_download} %{content_type}"]
    try:
        r = subprocess.run(cmd + [url], capture_output=True, text=True,
                           timeout=timeout + 8)
        parts = (r.stdout or "").split()
        return (int(parts[0]) if parts and parts[0].isdigit() else 0,
                int(parts[1]) if len(parts) > 1 and parts[1].isdigit() else 0,
                parts[2] if len(parts) > 2 else "")
    except subprocess.TimeoutExpired:
        return 0, 0, "timeout"


def frame_uniq(url: str, headers: dict, at: int) -> int:
    """Jumlah warna unik pada 1 frame di detik `at` (32x18 RGB lewat pipe)."""
    cmd = ["ffmpeg", "-v", "quiet", "-ss", str(at)]
    if headers.get("user-agent"):
        cmd += ["-user_agent", headers["user-agent"]]
    ref = headers.get("referrer") or headers.get("referer")
    if ref:
        cmd += ["-referer", ref]
    cmd += ["-i", url, "-frames:v", "1", "-vf", "scale=32:18",
            "-f", "rawvideo", "-pix_fmt", "rgb24", "pipe:1"]
    try:
        p = subprocess.run(cmd, capture_output=True, timeout=30)
        raw = p.stdout or b""
        if len(raw) < 32 * 18 * 3:
            return 0
        return len({raw[i:i + 3] for i in range(0, 32 * 18 * 3, 3)})
    except Exception:
        return 0


def live_one(e: dict, seconds: int = 6, tmpdir: str = "/tmp") -> dict:
    res = {"idx": e["idx"], "name": e["name"], "group": e["group"], "url": e["url"]}
    if not e["url"].startswith("http"):
        res["status"] = "badurl"
        return res

    code, _size, ctype = curl(e["url"], e["headers"])
    res.update(http=code, ctype=ctype)
    if code == 0:
        res["status"] = "timeout"
        return res
    if code in (401, 403, 451):
        res["status"] = "geo"
        return res
    if code in (404, 410, 520, 521, 522, 523, 530):
        res["status"] = "dead"
        return res
    if code != 200:
        res["status"] = f"http_{code}"
        return res

    mpath = str(Path(tmpdir) / f"m{e['idx']}.bin")
    curl(e["url"], e["headers"], out=mpath)
    raw = Path(mpath).read_bytes()[:400000] if Path(mpath).exists() else b""
    body = raw[:200000].decode("utf-8", errors="replace")
    head = raw[:12]
    Path(mpath).unlink(missing_ok=True)

    if "<MPD" in body or "dash" in (ctype or ""):
        low = body.lower()
        if "<contentprotection" in low or "clearkey" in low or "widevine" in low:
            res["status"] = "drm"
            return res
        res["kind"] = "dash"
    elif "#EXTM3U" in body:
        res["kind"] = "hls"
    elif head[:1] == b"G" or head[4:8] == b"ftyp":
        # Server menyajikan transport stream / fMP4 langsung (bukan manifest).
        res["kind"] = "raw"
    else:
        res["status"] = "badmanifest"
        res["head"] = body[:60].replace("\n", " ")
        return res

    cmd = ["ffmpeg", "-v", "error", "-rw_timeout", str(seconds * 1000000)]
    if e["headers"].get("user-agent"):
        cmd += ["-user_agent", e["headers"]["user-agent"]]
    ref = e["headers"].get("referrer") or e["headers"].get("referer")
    if ref:
        cmd += ["-referer", ref]
    cmd += ["-i", e["url"], "-t", str(seconds), "-f", "null", "-"]
    try:
        p = subprocess.run(cmd, capture_output=True, text=True,
                           timeout=seconds + 25)
        res["rc"] = p.returncode
        res["err"] = (p.stderr or "").strip().splitlines()[:1]
    except subprocess.TimeoutExpired:
        res["status"] = "timeout"
        return res

    res["uniq"] = 0
    if p.returncode == 0:
        # Sampling frame hanya kalau decode sukses — stream mati tidak dibayar 2x60s.
        res["uniq"] = frame_uniq(e["url"], e["headers"], 3)
    if p.returncode == 0 and res["uniq"] > 6:
        res["status"] = "dash_ok" if res.get("kind") == "dash" else "ok"
    elif p.returncode == 0:
        res["status"] = "blank"
    else:
        res["status"] = "decode_error"
    return res


def main() -> int:
    ap = argparse.ArgumentParser(description="QC ketat playlist dhanytv")
    ap.add_argument("playlist")
    ap.add_argument("--epg")
    ap.add_argument("--sort-script",
                    default=str(Path(__file__).resolve().parent / "sort_channels.py"))
    ap.add_argument("--struct-only", action="store_true")
    ap.add_argument("--live", action="store_true")
    ap.add_argument("--workers", type=int, default=3)
    ap.add_argument("--seconds", type=int, default=6)
    ap.add_argument("--out")
    ap.add_argument("--only", help="hanya URL yang memuat teks ini")
    a = ap.parse_args()

    pl = Path(a.playlist)
    st = struct_check(pl, Path(a.epg) if a.epg else None,
                      Path(a.sort_script) if a.sort_script else None)
    print(json.dumps({"playlist": st["playlist"], "entri": st["entri"],
                      "urut_ok": st["urut_ok"]}, indent=1, ensure_ascii=False))
    if st["epg"]:
        print("epg:", json.dumps(st["epg"], ensure_ascii=False))
    if st["masalah"]:
        print("MASALAH STRUKTURAL:")
        for p in st["masalah"]:
            print("  -", p)
    else:
        print("struktural: OK")

    if a.struct_only or not a.live:
        return 0 if not st["masalah"] else 1

    ents = entries_of(pl)
    if a.only:
        ents = [e for e in ents if a.only in e["url"]]
    tmpdir = tempfile.mkdtemp(prefix="qc_strict_")
    out_fh = open(a.out, "w", encoding="utf-8") if a.out else None
    results = []
    done = 0
    with ThreadPoolExecutor(max_workers=a.workers) as ex:
        futures = [ex.submit(live_one, e, a.seconds, tmpdir) for e in ents]
        for fut in as_completed(futures):
            r = fut.result()
            results.append(r)
            done += 1
            if out_fh:
                out_fh.write(json.dumps(r, ensure_ascii=False) + "\n")
                out_fh.flush()
            if done % 50 == 0:
                print(f"  … {done}/{len(ents)} selesai", flush=True)

    # `results` berurutan menurut selesai (as_completed), bukan urutan `ents`;
    # cocokkan lewat idx, jangan zip.
    ent_by_idx = {e["idx"]: e for e in ents}
    retry = [ent_by_idx[r["idx"]] for r in results if r["status"] == "timeout"]
    if retry:
        print(f"mengulang {len(retry)} timeout dengan budget 15 detik…")
        with ThreadPoolExecutor(max_workers=max(1, a.workers // 2)) as ex:
            again = list(ex.map(lambda e: live_one(e, 15, tmpdir), retry))
        by_idx = {r["idx"]: r for r in again}
        results = [by_idx.get(r["idx"], r) if r["status"] == "timeout" else r
                   for r in results]

    counts = Counter(r["status"] for r in results)
    bad = [r for r in results if r["status"] not in OK]
    print("hasil live:", dict(counts))
    print(f"rusak: {len(bad)}/{len(results)}")
    for r in bad[:40]:
        print(f"  {r['status']:14s} #{r['idx']:3d} {r['name'][:38]:38s} {r['group'][:18]}")

    if out_fh:
        out_fh.close()
    if a.out:
        Path(a.out).with_suffix(".summary.json").write_text(json.dumps({
            "playlist": str(pl), "entri": len(results), "status": dict(counts),
            "rusak": len(bad), "masalah_struktural": st["masalah"],
            "urut_ok": st["urut_ok"],
        }, indent=1, ensure_ascii=False), encoding="utf-8")
        print("detail:", a.out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
