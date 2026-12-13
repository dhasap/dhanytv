"""Uji repair_playlist.py tanpa jaringan: guard --max-drop-pct & header saat swap."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "repair_playlist.py"
sys.path.insert(0, str(SCRIPT.parent))
import repair_playlist as rp  # noqa: E402

AST = "https://astatv.karaa.web.id/api/s/{}.m3u8"


def _run(playlist: str, results: list[dict], *extra: str) -> tuple[int, str, str]:
    """Jalankan repair_playlist.py ke --out; kembalikan (rc, stdout, isi out)."""
    with tempfile.TemporaryDirectory() as d:
        pl = os.path.join(d, "in.m3u")
        js = os.path.join(d, "check.json")
        out = os.path.join(d, "out.m3u")
        Path(pl).write_text(playlist, encoding="utf-8")
        Path(js).write_text(json.dumps(results), encoding="utf-8")
        proc = subprocess.run([sys.executable, str(SCRIPT), pl, js, "--out", out, *extra],
                              capture_output=True, text=True)
        text = Path(out).read_text(encoding="utf-8") if os.path.exists(out) else ""
        return proc.returncode, proc.stdout + proc.stderr, text


def _res(url: str, status: str, name: str = "", tvg_id: str = "") -> dict:
    return {"url": url, "status": status, "name": name, "tvg_id": tvg_id}


class MaxDropPctTest(unittest.TestCase):
    def test_untested_rows_do_not_dilute_percentage(self):
        # 2 baris astatv diuji, keduanya mati; 20 baris lain tidak diuji.
        lines = ["#EXTM3U"]
        results = []
        for i in range(2):
            lines += [f'#EXTINF:-1 tvg-id="a{i}",Astatv {i}', AST.format(i)]
            results.append(_res(AST.format(i), "404", f"Astatv {i}"))
        for i in range(20):
            lines += [f'#EXTINF:-1 tvg-id="o{i}",Other {i}', f"https://other.example/{i}.m3u8"]
        rc, out, text = _run("\n".join(lines) + "\n", results, "--max-drop-pct", "25")
        self.assertEqual(rc, 2, out)          # 2/2 diuji dibuang = 100% > 25%
        self.assertIn("2/2", out)
        self.assertEqual(text, "")            # tidak ada yang ditulis

    def test_replaced_not_double_counted(self):
        # A mati punya kembaran astatv T yang ok; D mati tanpa kembaran.
        # Diuji = 3 (A, T, D), dibuang 1 = 33% -> harus abort di batas 30%.
        pl = "\n".join([
            "#EXTM3U",
            '#EXTINF:-1 tvg-id="Foo.id",Foo', "https://dead.example/foo.m3u8",
            '#EXTINF:-1 tvg-id="Foo.id",Foo (2)', AST.format(7),
            '#EXTINF:-1 tvg-id="Bar.id",Bar', "https://dead.example/bar.m3u8",
        ]) + "\n"
        results = [
            _res("https://dead.example/foo.m3u8", "404", "Foo", "Foo.id"),
            _res(AST.format(7), "ok", "Foo (2)", "Foo.id"),
            _res("https://dead.example/bar.m3u8", "404", "Bar", "Bar.id"),
        ]
        rc, out, _ = _run(pl, results, "--max-drop-pct", "30")
        self.assertEqual(rc, 2, out)
        self.assertIn("1/3", out)
        rc, out, text = _run(pl, results, "--max-drop-pct", "40")
        self.assertEqual(rc, 0, out)
        self.assertNotIn("bar.m3u8", text)

    def test_safe_only_help_matches_code(self):
        self.assertIn("dns", rp.SAFE_ONLY_DEAD)
        proc = subprocess.run([sys.executable, str(SCRIPT), "--help"],
                              capture_output=True, text=True)
        help_text = " ".join(proc.stdout.split())
        self.assertNotIn("DNS dibiarkan", help_text)
        self.assertIn("DNS", help_text)


class SwapHeadersTest(unittest.TestCase):
    def test_old_headers_dropped_on_swap(self):
        pl = "\n".join([
            "#EXTM3U",
            '#EXTINF:-1 tvg-id="Foo.id" group-title="X",Foo',
            "#KODIPROP:inputstream=inputstream.adaptive",
            "#KODIPROP:inputstream.adaptive.manifest_type=hls",
            "#KODIPROP:inputstream.adaptive.stream_headers=Referer=https://old.example/",
            "#EXTVLCOPT:http-user-agent=OldUA",
            "#EXTVLCOPT:http-referrer=https://old.example/",
            "https://dead.example/foo.m3u8",
            "",
            '#EXTINF:-1 tvg-id="Foo.id" group-title="X",Foo (2)',
            AST.format(7),
        ]) + "\n"
        results = [
            _res("https://dead.example/foo.m3u8", "404", "Foo", "Foo.id"),
            _res(AST.format(7), "ok", "Foo (2)", "Foo.id"),
        ]
        rc, out, text = _run(pl, results, "--max-drop-pct", "0")
        self.assertEqual(rc, 0, out)
        first = text.split("\n\n")[0]
        self.assertNotIn("#EXTVLCOPT", first)
        self.assertNotIn("manifest_type", first)
        self.assertNotIn("stream_headers", first)
        self.assertNotIn("dead.example", first)
        self.assertIn(AST.format(7), first)
        # Baris lain milik entri dibiarkan apa adanya.
        self.assertIn("#KODIPROP:inputstream=inputstream.adaptive", first)
        self.assertIn('#EXTINF:-1 tvg-id="Foo.id" group-title="X",Foo', first)

    def test_unswapped_entries_keep_headers(self):
        pl = "\n".join([
            "#EXTM3U",
            '#EXTINF:-1 tvg-id="Keep.id",Keep',
            "#EXTVLCOPT:http-user-agent=UA",
            "https://alive.example/keep.m3u8",
        ]) + "\n"
        rc, out, text = _run(pl, [_res("https://alive.example/keep.m3u8", "ok", "Keep")],
                             "--max-drop-pct", "0")
        self.assertEqual(rc, 0, out)
        self.assertIn("#EXTVLCOPT:http-user-agent=UA", text)

    def test_is_stale_header(self):
        self.assertTrue(rp.is_stale_header("#EXTVLCOPT:http-referrer=x"))
        self.assertTrue(rp.is_stale_header("#KODIPROP:inputstream.adaptive.manifest_type=mpd"))
        self.assertTrue(rp.is_stale_header("#KODIPROP:inputstream.adaptive.stream_headers=a=b"))
        self.assertFalse(rp.is_stale_header("#KODIPROP:inputstream=inputstream.adaptive"))
        self.assertFalse(rp.is_stale_header('#EXTINF:-1 tvg-id="x",X'))


if __name__ == "__main__":
    unittest.main()
