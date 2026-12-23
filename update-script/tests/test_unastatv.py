#!/usr/bin/env python3
"""Uji unastatv.process — jalankan: python3 -m unittest discover -s update-script/tests"""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import unastatv as U  # noqa: E402

SNAP = {
    "871": {"id": "871", "name": "SCTV", "url": "https://cdn.example/sctv.m3u8",
            "ua": "UA-SCTV", "ref": "https://www.dens.tv/", "logo": "https://cdn.example/sctv.png"},
    "4641": {"id": "4641", "name": "D-Sports", "url": "https://cdn.example/ds.mpd",
             "kid": "k123", "key": "v456", "logo": ""},
    "9999": {"id": "9999", "name": "WV Only", "url": "https://cdn.example/wv.mpd",
             "drmType": "widevine", "logo": "https://cdn.example/wv.png"},
}


class UnastatvProcess(unittest.TestCase):
    def test_ganti_url_ua_ref_logo(self):
        src = (
            '#EXTM3U\n'
            '#EXTINF:-1 tvg-id="871" tvg-logo="https://astatv.karaa.web.id/api/lg?t=ABC" '
            'group-title="Indonesia Channels",SCTV HD\n'
            'https://astatv.karaa.web.id/api/s/871.m3u8\n'
        )
        out, rep = U.process(src, SNAP)
        self.assertNotIn('astatv.karaa.web.id', out)
        self.assertIn('https://cdn.example/sctv.m3u8', out)
        self.assertIn('#EXTVLCOPT:http-user-agent=UA-SCTV', out)
        self.assertIn('#EXTVLCOPT:http-referrer=https://www.dens.tv/', out)
        self.assertIn('tvg-logo="https://cdn.example/sctv.png"', out)
        self.assertEqual(rep['replaced'], 1)

    def test_dash_clearkey_dapat_properti(self):
        src = (
            '#EXTM3U\n'
            '#EXTINF:-1 tvg-id="4641" tvg-logo="" group-title="Sports",D-Sports\n'
            'https://astatv.karaa.web.id/api/h/4641.m3u8\n'
        )
        out, rep = U.process(src, SNAP)
        self.assertIn('https://cdn.example/ds.mpd', out)
        self.assertIn('#KODIPROP:inputstreamaddon=inputstream.adaptive', out)
        self.assertIn('#KODIPROP:inputstream.adaptive.manifest_type=dash', out)
        self.assertIn('#KODIPROP:inputstream.adaptive.license_type=org.w3.clearkey', out)
        self.assertIn('#KODIPROP:inputstream.adaptive.license_key=k123:v456', out)

    def test_widevine_tanpa_ck_dibuang(self):
        src = (
            '#EXTM3U\n'
            '#EXTINF:-1 tvg-id="9999" tvg-logo="https://astatv.karaa.web.id/logo/9999.png" '
            'group-title="Sports",WV Only\n'
            'https://astatv.karaa.web.id/api/s/9999.m3u8\n'
        )
        out, rep = U.process(src, SNAP)
        self.assertNotIn('9999.m3u8', out)
        self.assertEqual(rep['dropped'], 1)

    def test_entri_non_astatv_tidak_disentuh(self):
        src = (
            '#EXTM3U\n'
            '#EXTINF:-1 tvg-id="tvri.world" group-title="TVRI",TVRI World\n'
            'https://ott-balancer.tvri.go.id/live/eds/TVRIWorld/hls/TVRIWorld.m3u8\n'
        )
        out, rep = U.process(src, SNAP)
        self.assertEqual(out, src)
        self.assertEqual(rep['replaced'], 0)


if __name__ == '__main__':
    unittest.main()
