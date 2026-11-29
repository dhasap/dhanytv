#!/usr/bin/env python3
"""Uji ketat sort_channels.py — jalankan: python3 -m unittest discover -s update-script/tests"""
from __future__ import annotations

import json
import subprocess
import sys
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
SCRIPT = REPO / "update-script" / "sort_channels.py"
sys.path.insert(0, str(SCRIPT.parent))

import sort_channels as S  # noqa: E402

HEADER = ('#EXTM3U url-tvg="https://example/epg.xml" x-tvg-url="https://example/epg.xml"')

FIXTURE = HEADER + """

#KODIPROP:inputstream.adaptive.license_type=clearkey
#KODIPROP:inputstream.adaptive.license_key=aaaa:bbbb
#EXTINF:-1 tvg-id="SCTV.id" group-title="Indonesia Channels",SCTV HD
https://cdn.example/sctv-1.m3u8

#EXTVLCOPT:http-user-agent=Mozilla/5.0
#EXTINF:-1 tvg-id="SCTV.id" group-title="Indonesia Channels",SCTV (Vidio)
https://cdn.example/sctv-2.m3u8

#EXTINF:-1 tvg-id="ANTV.id" group-title="Indonesia Channels",ANTV HD
https://cdn.example/antv.m3u8

#EXTINF:-1 tvg-id="Zeta.id" group-title="Local Channels",Zeta TV
https://cdn.example/zeta.m3u8

#EXTINF:-1 tvg-id="beIN1.id" group-title="Sports",beIN Sports 1
https://cdn.example/bein1.m3u8

#EXTINF:-1 tvg-id="beIN1b.id" group-title="Sports",beIN Sports 1 (Vision+)
https://cdn.example/bein1-alt.m3u8
"""

POP = {"version": 1, "tiers": [
    {"tier": 0, "label": "ID", "kanal": ["SCTV", "ANTV"]},
    {"tier": 1, "label": "Pay", "kanal": ["beIN Sports 1"]},
]}


class SortTests(unittest.TestCase):
    def setUp(self):
        import tempfile
        self.dir = Path(tempfile.mkdtemp())
        self.pl = self.dir / "p.m3u"
        self.pl.write_text(FIXTURE, encoding="utf-8")
        self.pop = self.dir / "pop.json"
        self.pop.write_text(json.dumps(POP), encoding="utf-8")

    def run_script(self, *args) -> subprocess.CompletedProcess:
        return subprocess.run([sys.executable, str(SCRIPT), *args],
                              capture_output=True, text=True)

    def test_props_stay_attached(self):
        """Baris KODIPROP sebelum EXTINF tidak boleh lepas dari induknya."""
        _, entries, _ = S.read_playlist(self.pl)
        sctv = [e for e in entries if e.name == "SCTV HD"][0]
        self.assertEqual(sctv.lines[0].startswith("#KODIPROP"), True)
        self.assertIn("license_key=aaaa:bbbb", "\n".join(sctv.lines))

        out = self.dir / "o.m3u"
        self.run_script(str(self.pl), "--output", str(out),
                        "--popularity", str(self.pop))
        text = out.read_text(encoding="utf-8")
        blocks = [b for b in text.split("\n\n") if "license_key=aaaa:bbbb" in b]
        self.assertEqual(len(blocks), 1, "bundel ClearKey hilang/terduplikasi")
        self.assertIn("#EXTINF", blocks[0])
        self.assertIn("https://cdn.example/sctv-1.m3u8", blocks[0])

    def test_fallback_grouping_and_numbering(self):
        out = self.dir / "o.m3u"
        r = self.run_script(str(self.pl), "--output", str(out),
                            "--popularity", str(self.pop))
        self.assertEqual(r.returncode, 0, r.stderr)
        names = [S.channel_name(l) for l in out.read_text(encoding="utf-8").splitlines()
                 if l.startswith("#EXTINF")]
        self.assertEqual(names.count("SCTV HD"), 1)
        self.assertTrue(any(n.startswith("SCTV HD (2)") or n.startswith("SCTV (2)")
                            for n in names), names)
        # fallback harus tepat SETELAH sumber utama
        i = names.index("SCTV HD")
        self.assertRegex(names[i + 1], r"^SCTV.*\(2\)$")

    def test_order_follows_popularity(self):
        out = self.dir / "o.m3u"
        self.run_script(str(self.pl), "--output", str(out),
                        "--popularity", str(self.pop))
        names = [S.channel_name(l) for l in out.read_text(encoding="utf-8").splitlines()
                 if l.startswith("#EXTINF")]
        self.assertTrue(names[0].startswith("SCTV"))
        self.assertIn("ANTV", names[2] + names[3])
        idx_bein = next(i for i, n in enumerate(names) if n.startswith("beIN"))
        idx_zeta = next(i for i, n in enumerate(names) if n.startswith("Zeta"))
        self.assertLess(idx_bein, idx_zeta)

    def test_idempotent(self):
        a = self.dir / "a.m3u"
        b = self.dir / "b.m3u"
        self.run_script(str(self.pl), "--output", str(a), "--popularity", str(self.pop))
        self.run_script(str(a), "--output", str(b), "--popularity", str(self.pop))
        self.assertEqual(a.read_text(), b.read_text())

    def test_no_entry_lost_or_duplicated(self):
        out = self.dir / "o.m3u"
        self.run_script(str(self.pl), "--output", str(out), "--popularity", str(self.pop))
        _, before, _ = S.read_playlist(self.pl)
        _, after, _ = S.read_playlist(out)
        self.assertEqual(len(before), len(after))
        self.assertEqual(sorted(e.url for e in before), sorted(e.url for e in after))
        self.assertEqual(S.invariants(before)["tvg_ids"], S.invariants(after)["tvg_ids"])
        self.assertEqual(S.invariants(before)["prop_lines"],
                         S.invariants(after)["prop_lines"])

    def test_check_mode(self):
        unsorted = self.run_script(str(self.pl), "--check", "--popularity", str(self.pop))
        self.assertEqual(unsorted.returncode, 1)
        out = self.dir / "o.m3u"
        self.run_script(str(self.pl), "--output", str(out), "--popularity", str(self.pop))
        check = self.run_script(str(out), "--check", "--popularity", str(self.pop))
        self.assertEqual(check.returncode, 0, check.stderr)


if __name__ == "__main__":
    unittest.main()
