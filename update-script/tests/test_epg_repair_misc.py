"""Uji tanpa jaringan: fix_astatv_logos (urlopen di-mock), sort_channels --check,
make_televizo (tag catch-up & penomoran fallback)."""

from __future__ import annotations

import socket
import sys
import tempfile
import unittest
import urllib.error
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import fix_astatv_logos as fl  # noqa: E402
import make_televizo as tv  # noqa: E402
import sort_channels as sc  # noqa: E402

URL = "https://astatv.karaa.web.id/logo/1.png"


def _http_error(code: int) -> urllib.error.HTTPError:
    return urllib.error.HTTPError(URL, code, "x", {}, None)


class _Resp:
    status = 200

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


class LogoCheckTest(unittest.TestCase):
    def check(self, *effects):
        with mock.patch.object(fl.urllib.request, "urlopen", side_effect=list(effects)):
            return fl.check_url(URL)[1]

    def test_ok_keeps_logo(self):
        self.assertTrue(self.check(_Resp()))

    def test_404_and_410_are_dead(self):
        self.assertFalse(self.check(_http_error(404)))
        self.assertFalse(self.check(_http_error(410)))

    def test_transient_errors_keep_logo(self):
        for code in (429, 500, 502, 503, 403):
            self.assertTrue(self.check(_http_error(code)), code)
        self.assertTrue(self.check(socket.timeout("timed out")))
        self.assertTrue(self.check(urllib.error.URLError("dns")))
        self.assertTrue(self.check(RuntimeError("boom")))

    def test_head_rejected_then_get(self):
        self.assertFalse(self.check(_http_error(405), _http_error(404)))
        self.assertTrue(self.check(_http_error(405), _http_error(503)))
        self.assertTrue(self.check(_http_error(501), TimeoutError()))
        self.assertTrue(self.check(_http_error(405), _Resp()))


def _pl(names: list[str]) -> str:
    out = ["#EXTM3U", ""]
    for i, n in enumerate(names):
        out += [f'#EXTINF:-1 tvg-id="c{i}" group-title="News",{n}', f"https://e/{i}.m3u8", ""]
    return "\n".join(out)


class SortCheckTest(unittest.TestCase):
    def read(self, text: str):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "pl.m3u"
            p.write_text(text, encoding="utf-8")
            return sc.read_playlist(p)

    def test_split_fallback_detected(self):
        _, entries, _ = self.read(_pl(["Alpha", "Beta", "Alpha (2)"]))
        self.assertEqual(sc.split_keys(entries), ["alpha"])
        problems = sc.check_sorted(sc.build_blocks(entries), {}, entries)
        self.assertTrue(any("bersebelahan" in p for p in problems), problems)

    def test_adjacent_fallback_ok(self):
        _, entries, _ = self.read(_pl(["Alpha", "Alpha (2)", "Beta"]))
        self.assertEqual(sc.split_keys(entries), [])
        problems = sc.check_sorted(sc.build_blocks(entries), {}, entries)
        self.assertFalse(any("bersebelahan" in p for p in problems), problems)

    def test_apply_then_check_passes(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "pl.m3u"
            p.write_text(_pl(["Beta", "Alpha HD", "Gamma", "Alpha (V+)"]), encoding="utf-8")
            pop = Path(d) / "pop.json"
            pop.write_text('{"tiers": []}', encoding="utf-8")
            argv = ["sort_channels.py", str(p), "--popularity", str(pop)]
            with mock.patch.object(sys, "argv", argv + ["--check"]), \
                    mock.patch("sys.stdout"), mock.patch("sys.stderr"):
                self.assertEqual(sc.main(), 1)
            with mock.patch.object(sys, "argv", argv + ["--apply"]), mock.patch("sys.stdout"):
                self.assertEqual(sc.main(), 0)
            with mock.patch.object(sys, "argv", argv + ["--check"]), mock.patch("sys.stdout"):
                self.assertEqual(sc.main(), 0)


def _entry(name: str, tags=None) -> tv.Entry:
    return tv.Entry(attrs=[("tvg-id", "x.id"), ("group-title", "G")], name=name,
                    tags=list(tags or []), url=f"https://e/{name}.m3u8")


class TelevizoTest(unittest.TestCase):
    def test_catchup_tags_stripped(self):
        e = _entry("X", ["#KODIPROP:inputstream=inputstream.adaptive",
                         "#EXT-X-CATCHUP:type=shift",
                         "#catchup-source=https://e/{utc}",
                         "#KODIPROP:catchup_days=7"])
        out = tv.render_entry(e, [])
        self.assertNotIn("atch", out.replace("#EXTINF", ""))
        self.assertIn("#KODIPROP:inputstream=inputstream.adaptive", out)

    def test_primary_name_untouched(self):
        items = [_entry("SCTV HD"), _entry("SCTV (2)")]
        self.assertEqual(tv.renumber_fallbacks(items), 0)
        self.assertEqual([e.name for e in items], ["SCTV HD", "SCTV (2)"])

    def test_dropped_primary_promotes_fallback(self):
        items = [_entry("beIN Sports 1 (2)"), _entry("beIN Sports 1 (3)")]
        self.assertEqual(tv.renumber_fallbacks(items), 2)
        self.assertEqual([e.name for e in items], ["beIN Sports 1", "beIN Sports 1 (2)"])

    def test_gap_in_fallbacks_renumbered(self):
        items = [_entry("Metro TV HD"), _entry("Metro TV (3)")]
        self.assertEqual(tv.renumber_fallbacks(items), 1)
        self.assertEqual([e.name for e in items], ["Metro TV HD", "Metro TV (2)"])


if __name__ == "__main__":
    unittest.main()
