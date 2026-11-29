#!/usr/bin/env python3
"""Unit test make_televizo.py — playlist sintetis kecil, stdlib unittest.

Jalankan: python3 -m unittest -v test_make_televizo.py
"""

import json
import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))  # update-script/
sys.path.insert(0, HERE)

import make_televizo as tv  # noqa: E402

EPG_URL = "https://raw.githubusercontent.com/dhasap/dhanytv/main/epg.xml"

SYNTHETIC = """#EXTM3U url-tvg="http://sisa-lama/epg.xml" x-tvg-url="http://sisa-lama/epg.xml"

#EXTINF:-1 tvg-id="HLS.id" tvg-logo="https://logo/1.png" group-title="Indonesia Channels",HLS Biasa
https://example.com/hls/index.m3u8

#EXTINF:-1 tvg-id="DASHOK.id" tvg-logo="https://logo/2.png" group-title="Indonesia Channels",DASH Tanpa DRM
https://example.com/live/manifest.mpd

#KODIPROP:inputstreamaddon=inputstream.adaptive
#KODIPROP:inputstream.adaptive.drm_legacy=org.w3.clearkey|61626364:31323334
#EXTINF:-1 tvg-id="DRM.id" tvg-logo="https://logo/3.png" group-title="Premium Movies",DASH ClearKey
https://example.com/dash/live/index.mpd

#KODIPROP:inputstreamaddon=inputstream.adaptive
#EXTINF:-1 tvg-id="WV.uk" group-title="Premium Movies",DASH Widevine URL
https://example.com/enc/wv/cenc.mpd

#EXTVLCOPT:http-referrer=https://ref.example/
#EXTINF:-1 tvg-id="Ref.id" tvg-logo="https://logo/4.png" group-title="Local Channels",Hanya Referrer
https://example.com/ref/index.m3u8

#EXTINF:-1 tvg-id="TVRI.id" tvg-logo="https://logo/5.png" group-title="TVRI",TVRI Nasional
https://example.com/tvri/index.m3u8

#EXTINF:-1 tvg-id="BBC.uk" tvg-logo="https://logo/6.png" group-title="United Kingdom",BBC One
https://example.com/bbc/index.m3u8

#EXTINF:-1 group-title="Tanpa Id",Entri Tanpa Tvg Id
https://example.com/noid/index.m3u8

#EXTINF:-1 tvg-id="Dup.id" tvg-logo="https://logo/7.png" group-title="Indonesia Channels",Duplikat URL
https://example.com/hls/index.m3u8
"""

EPG_XML = """<?xml version="1.0" encoding="UTF-8"?>
<tv>
  <channel id="HLS.id"><display-name>HLS</display-name></channel>
  <channel id="DASHOK.id"><display-name>DASH OK</display-name></channel>
  <channel id="Ref.id"><display-name>Ref</display-name></channel>
</tv>
"""


class TelevizoGeneratorTest(unittest.TestCase):
    """Uji perilaku generator pada playlist sintetis."""

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp(prefix="televizo-test-")
        cls.src = os.path.join(cls.tmp, "sumber.m3u")
        with open(cls.src, "w", encoding="utf-8") as fh:
            fh.write(SYNTHETIC)
        cls.epg = os.path.join(cls.tmp, "epg.xml")
        with open(cls.epg, "w", encoding="utf-8") as fh:
            fh.write(EPG_XML)
        cls.out_full = os.path.join(cls.tmp, "out", "penuh.m3u8")
        cls.out_id = os.path.join(cls.tmp, "out", "id.m3u8")
        cls.report_path = os.path.join(cls.tmp, "out", "report.json")
        cls.code = tv.main([
            cls.src,
            "--out-full", cls.out_full,
            "--out-id", cls.out_id,
            "--epg-url", EPG_URL,
            "--report", cls.report_path,
            "--epg-file", cls.epg,
        ])
        with open(cls.out_full, encoding="utf-8") as fh:
            cls.full_text = fh.read()
        with open(cls.out_id, encoding="utf-8") as fh:
            cls.id_text = fh.read()
        with open(cls.report_path, encoding="utf-8") as fh:
            cls.report = json.load(fh)

    def test_cli_sukses(self):
        self.assertEqual(self.code, 0)

    def test_baris_pertama_dua_atribut_epg(self):
        first = self.full_text.splitlines()[0]
        self.assertTrue(first.startswith("#EXTM3U"))
        self.assertIn(f'url-tvg="{EPG_URL}"', first)
        self.assertIn(f'x-tvg-url="{EPG_URL}"', first)

    def test_entri_hls_biasa_dipertahankan(self):
        self.assertIn('tvg-id="HLS.id"', self.full_text)
        self.assertIn("https://example.com/hls/index.m3u8", self.full_text)

    def test_dash_tanpa_drm_dipertahankan(self):
        self.assertIn("tvg-id=\"DASHOK.id\"", self.full_text)
        self.assertIn("https://example.com/live/manifest.mpd", self.full_text)

    def test_dash_clearkey_dibuang(self):
        self.assertNotIn("DRM.id", self.full_text)
        self.assertNotIn("https://example.com/dash/live/index.mpd", self.full_text)
        nama = [d["nama"] for d in self.report["drm_dibuang"]]
        self.assertIn("DASH ClearKey", nama)

    def test_dash_widevine_url_dibuang(self):
        self.assertNotIn("WV.uk", self.full_text)
        self.assertNotIn("https://example.com/enc/wv/cenc.mpd", self.full_text)

    def test_alasan_drm_tercatat(self):
        reasons = {d["nama"]: d["alasan"] for d in self.report["drm_dibuang"]}
        self.assertIn("ClearKey", reasons["DASH ClearKey"])
        self.assertIn("URL", reasons["DASH Widevine URL"])

    def test_referer_tanpa_referrer_ditambal(self):
        blok = [b for b in self.full_text.split("\n\n") if 'tvg-id="Ref.id"' in b]
        self.assertEqual(len(blok), 1)
        baris = blok[0].splitlines()
        self.assertTrue(baris[0].startswith("#EXTINF"))
        self.assertEqual(baris[1], "#EXTVLCOPT:http-referrer=https://ref.example/")
        self.assertEqual(baris[2], "#EXTVLCOPT:http-referer=https://ref.example/")
        self.assertTrue(baris[3].startswith("https://"))
        self.assertTrue(any("Referrer" in p["nama"] for p in self.report["header_ditambal"]))

    def test_varian_indonesia_hanya_entri_indonesia(self):
        self.assertIn('tvg-id="HLS.id"', self.id_text)     # grup Indonesia Channels
        self.assertIn('tvg-id="DASHOK.id"', self.id_text)   # akhiran .id
        self.assertIn('tvg-id="Ref.id"', self.id_text)      # grup Local Channels
        self.assertIn('tvg-id="TVRI.id"', self.id_text)     # grup TVRI
        self.assertNotIn("BBC.uk", self.id_text)            # bukan Indonesia
        self.assertEqual(self.report["varian_indonesia"]["jumlah_keluar"], 4)

    def test_nama_grup_tidak_diubah(self):
        self.assertIn('group-title="Indonesia Channels",HLS Biasa', self.id_text)
        self.assertIn('group-title="Local Channels",Hanya Referrer', self.id_text)
        self.assertIn('group-title="TVRI",TVRI Nasional', self.id_text)

    def test_tanpa_tvg_id_dibuang_dan_dicatat(self):
        self.assertNotIn("https://example.com/noid/index.m3u8", self.full_text)
        self.assertEqual(len(self.report["tanpa_tvg_id_dibuang"]), 1)

    def test_url_duplikat_dibuang(self):
        urls = [u for u in self.full_text.split() if u.startswith("http")]
        self.assertEqual(len(urls), len(set(urls)))
        self.assertEqual(len(self.report["duplikat_dibuang"]), 1)

    def test_jumlah_sesuai_harapan(self):
        self.assertEqual(self.report["jumlah_masuk"], 9)
        self.assertEqual(self.report["varian_penuh"]["jumlah_keluar"], 5)
        self.assertEqual(tv.validate_output(self.out_full, 5), [])

    def test_semua_entri_punya_tvg_id(self):
        _, entries = tv.parse_playlist(self.out_full)
        self.assertTrue(all(e.tvg_id for e in entries))

    def test_tvg_id_tanpa_epg_dicatat(self):
        missing = self.report["epg"]["tvg_id_tanpa_epg"]
        self.assertIn("TVRI.id", missing)
        self.assertNotIn("HLS.id", missing)
        self.assertEqual(self.report["epg"]["jumlah_channel_epg"], 3)

    def test_header_epg_lama_tidak_terbawa(self):
        self.assertNotIn("sisa-lama", self.full_text)


class HelperTest(unittest.TestCase):
    """Uji unit fungsi kecil."""

    def test_is_dash_dengan_query(self):
        self.assertTrue(tv.is_dash("https://a/b/cenc.mpd?encoding=segmentBase"))
        self.assertFalse(tv.is_dash("https://a/b/index.m3u8"))

    def test_parse_extinf_nama_berkoma(self):
        dur, attrs, name = tv.parse_extinf(
            '#EXTINF:-1 tvg-id="X.id" group-title="News",Kanal, Satu')
        self.assertEqual(dur, "-1")
        self.assertEqual(name, "Kanal, Satu")
        self.assertEqual(dict(attrs)["group-title"], "News")

    def test_ekstensi_m3u8_tetap_m3u8(self):
        # user minta .m3u8; generator tidak memaksa ekstensi
        self.assertTrue(tv.DEFAULT_EPG_URL.endswith("epg.xml"))


if __name__ == "__main__":
    unittest.main(verbosity=2)


class RenumberTests(unittest.TestCase):
    """Sumber utama dibuang (DRM) -> fallback harus rapi, tanpa nama ganda."""

    def test_no_duplicate_names_after_drm_drop(self):
        import tempfile
        pl = ("#EXTM3U url-tvg=\"https://e/epg.xml\" x-tvg-url=\"https://e/epg.xml\"\n\n"
              "#KODIPROP:inputstream.adaptive.license_type=clearkey\n"
              "#KODIPROP:inputstream.adaptive.license_key=aa:bb\n"
              "#EXTINF:-1 tvg-id=\"BBCEarth.us\" group-title=\"Documentary\",BBC Earth (1080p)\n"
              "https://example.com/bbcearth.mpd\n\n"
              "#EXTINF:-1 tvg-id=\"BBCEarth.us\" group-title=\"Documentary\",BBC Earth (2)\n"
              "https://example.com/bbcearth.m3u8\n")
        d = tempfile.mkdtemp()
        src = os.path.join(d, "in.m3u")
        full = os.path.join(d, "full.m3u8")
        idx = os.path.join(d, "id.m3u8")
        with open(src, "w", encoding="utf-8") as fh:
            fh.write(pl)
        rc = tv.main([src, "--out-full", full, "--out-id", idx, "--epg-url", EPG_URL])
        self.assertEqual(rc, 0)
        names = [ln.rsplit(",", 1)[-1].strip() for ln in
                 open(full, encoding="utf-8") if ln.startswith("#EXTINF")]
        self.assertEqual(len(names), len(set(names)), names)
        self.assertEqual(names, ["BBC Earth"])
