"""Test fix_astatv_logos tanpa jaringan: pencarian logo & pengosongan entri mati."""

import unittest

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from fix_astatv_logos import find_logos, blank_bad_logos  # noqa: E402

MAIN = [
    "#EXTM3U",
    '#EXTINF:-1 tvg-id="1" tvg-logo="https://astatv.karaa.web.id/logo/7094.png" group-title="UK",5Gold',
    "https://astatv.karaa.web.id/api/s/7094.m3u8",
    '#EXTINF:-1 tvg-id="2" tvg-logo="https://astatv.karaa.web.id/logo/5475.png" group-title="UK",5Live',
    "https://astatv.karaa.web.id/api/s/5475.m3u8",
    '#EXTINF:-1 tvg-id="3" tvg-logo="https://contoh-lain.com/l.png" group-title="X",Lain',
    "https://contoh-lain.com/stream.m3u8",
    "#EXTINF:-1 tvg-id=\"4\" group-title=\"Y\",TanpaLogo",
    "https://astatv.karaa.web.id/api/s/99.m3u8",
]


class TestFindLogos(unittest.TestCase):
    def test_hanya_host_yang_dituju(self):
        logos = find_logos(MAIN, "astatv.karaa.web.id")
        self.assertEqual(len(logos), 2)
        self.assertIn("https://astatv.karaa.web.id/logo/7094.png", logos)
        self.assertIn("https://astatv.karaa.web.id/logo/5475.png", logos)

    def test_host_lain_diabaikan(self):
        self.assertEqual(find_logos(MAIN, "contoh-lain.com"),
                         {"https://contoh-lain.com/l.png": "https://contoh-lain.com/l.png"})

    def test_tanpa_logo_tidak_error(self):
        self.assertEqual(find_logos(["#EXTM3U", "plain"], "astatv.karaa.web.id"), {})


class TestBlankBad(unittest.TestCase):
    def test_entri_mati_dikosongkan(self):
        out, n = blank_bad_logos(MAIN, {"https://astatv.karaa.web.id/logo/7094.png"})
        self.assertEqual(n, 1)
        self.assertIn('tvg-logo=""', out[1])
        # URL stream tidak berubah
        self.assertEqual(out[2], MAIN[2])

    def test_entri_hidup_tetap(self):
        out, n = blank_bad_logos(MAIN, {"https://astatv.karaa.web.id/logo/7094.png"})
        self.assertEqual(n, 1)
        self.assertIn("logo/5475.png", out[3])  # EXTINF entri 2 tetap utuh
        # logo host lain tidak tersentuh
        self.assertIn("contoh-lain.com/l.png", out[5])

    def test_semua_mati(self):
        out, n = blank_bad_logos(MAIN, {
            "https://astatv.karaa.web.id/logo/7094.png",
            "https://astatv.karaa.web.id/logo/5475.png",
        })
        self.assertEqual(n, 2)
        self.assertIn('tvg-logo=""', out[3])


if __name__ == "__main__":
    unittest.main()
