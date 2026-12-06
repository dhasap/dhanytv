#!/usr/bin/env python3
"""Uji repair_broken_tags di fix_tags.py — jalankan: python3 -m unittest discover -s update-script/tests"""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import fix_tags as F  # noqa: E402


class RepairBrokenTags(unittest.TestCase):
    def test_spasi_setelah_pagar(self):
        src = (
            "#EXTM3U\n"
            "# EXTINF:-1 tvg-id=\"CNN.id\" group-title=\"News\",CNN Int HD\n"
            "https://cdn.example/cnn.m3u8\n"
        )
        out, n = F.repair_broken_tags(src)
        self.assertEqual(n, 1)
        self.assertIn('#EXTINF:-1 tvg-id="CNN.id" group-title="News",CNN Int HD', out)
        self.assertNotIn("# EXTINF", out)

    def test_atribut_menempel(self):
        src = (
            "#EXTM3U\n"
            '#EXTINF:-1 group-title="News"tvg-id="CNN.id",CNN\n'
            "https://cdn.example/cnn.m3u8\n"
        )
        out, n = F.repair_broken_tags(src)
        self.assertEqual(n, 1)
        self.assertIn('"News" tvg-id="CNN.id"', out)

    def test_komentar_url_dibuang(self):
        src = (
            "#EXTM3U\n"
            "#EXTINF:-1 tvg-id=\"Hits.id\",Hits\n"
            "#http://bekas-sumber.example/rcti.m3u8\n"
            "https://cdn.example/hits.m3u8\n"
        )
        out, n = F.repair_broken_tags(src)
        self.assertEqual(n, 1)
        self.assertNotIn("#http://", out)
        self.assertIn("https://cdn.example/hits.m3u8", out)

    def test_komentar_hiasan_dibuang(self):
        src = (
            "#EXTM3U\n"
            "#EXTINF:-1 tvg-id=\"CGN.id\",CGN\n"
            "# <================ International Channels =================>\n"
            "https://cdn.example/cgn.m3u8\n"
        )
        out, n = F.repair_broken_tags(src)
        self.assertEqual(n, 1)
        self.assertNotIn("<======", out)

    def test_tag_lain_ikut_diperbaiki(self):
        src = (
            "#EXTM3U\n"
            "# EXTINF:-1 tvg-id=\"A.id\",A\n"
            "# EXT VLCOPT\n"
            "#EXTINF:-1 tvg-id=\"B.id\",B\n"
            "#  KODIPROP:inputstream.adaptive.manifest_type=mpd\n"
            "https://cdn.example/b.mpd\n"
        )
        out, n = F.repair_broken_tags(src)
        self.assertIn("#EXTINF:-1 tvg-id=\"B.id\",B", out)
        self.assertIn("#KODIPROP:inputstream.adaptive.manifest_type=mpd", out)
        # "EXT VLCOPT" bukan nama tag yang dikenal — biarkan apa adanya
        self.assertIn("# EXT VLCOPT", out)

    def test_durasi_hilang(self):
        src = (
            "#EXTM3U\n"
            '#EXTINF:- tvg-logo="https://cdn.example/l.png" group-title="AU",MFS\n'
            "https://cdn.example/mfs.m3u8\n"
        )
        out, n = F.repair_broken_tags(src)
        self.assertEqual(n, 1)
        self.assertIn('#EXTINF:-1 tvg-logo="https://cdn.example/l.png"', out)
        self.assertNotIn("#EXTINF:- tvg-logo", out)

    def test_durasi_normal_tak_berubah(self):
        src = "#EXTM3U\n#EXTINF:-1 tvg-id=\"A.id\",A\nhttps://cdn.example/a.m3u8\n"
        out, n = F.repair_broken_tags(src)
        self.assertEqual(n, 0)
        self.assertIn("#EXTINF:-1 tvg-id=\"A.id\",A", out)

    def test_url_tidak_terkoreksi_sebagai_tag(self):
        src = (
            "#EXTM3U\n"
            "#EXTINF:-1 tvg-id=\"A.id\",A\n"
            "https://cdn.example/a.m3u8\n"
        )
        out, n = F.repair_broken_tags(src)
        self.assertEqual(n, 0)
        self.assertIn("https://cdn.example/a.m3u8", out)


if __name__ == "__main__":
    unittest.main()
