"""Uji generate_epg.py tanpa jaringan: filter judul pasca-merge & pencocokan nama."""

from __future__ import annotations

import io
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
from contextlib import redirect_stdout
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import generate_epg as g  # noqa: E402


def _xmltv(channels: list[tuple[str, list[str]]], programmes: list[tuple[str, str, str]]) -> str:
    parts = ['<?xml version="1.0" encoding="UTF-8"?>', "<tv>"]
    for cid, names in channels:
        dn = "".join(f"<display-name>{n}</display-name>" for n in names)
        parts.append(f'<channel id="{cid}">{dn}</channel>')
    for cid, start, title in programmes:
        stop = start[:8] + f"{int(start[8:10]) + 1:02d}" + start[10:]
        parts.append(f'<programme channel="{cid}" start="{start} +0700" stop="{stop} +0700">'
                     f"<title>{title}</title></programme>")
    parts.append("</tv>")
    return "\n".join(parts)


def _playlist(rows: list[tuple[str, str]]) -> str:
    out = ["#EXTM3U"]
    for tvg_id, name in rows:
        out += [f'#EXTINF:-1 tvg-id="{tvg_id}" group-title="X",{name}', f"https://e/{tvg_id}.m3u8"]
    return "\n".join(out) + "\n"


def _info(tvg_id: str, name: str) -> g.PlaylistChannel:
    return g.PlaylistChannel(tvg_id=tvg_id, name=name)


class GenerateMixin:
    def generate(self, playlist: str, sources: list[str]):
        with tempfile.TemporaryDirectory() as d:
            m3u = Path(d) / "pl.m3u"
            m3u.write_text(playlist, encoding="utf-8")
            paths = []
            for i, xml in enumerate(sources):
                p = Path(d) / f"src{i}.xml"
                p.write_text(xml, encoding="utf-8")
                paths.append(p)
            out = Path(d) / "epg.xml"
            buf = io.StringIO()
            with redirect_stdout(buf):
                stats = g.generate(m3u, out, paths)
            root = ET.parse(out).getroot()
        return stats, root, buf.getvalue()


class PostMergeTitleFilterTest(GenerateMixin, unittest.TestCase):
    def test_display_name_from_other_source_is_filtered_not_fatal(self):
        # Sumber A (prioritas) menamai kanal "Foo Asia"; sumber B menamai "Foo"
        # dan punya programme berjudul "Foo Asia". Filter sumber B tidak
        # mengenal "Foo Asia", tetapi audit memakai display-name keluaran (A).
        src_a = _xmltv([("Foo.id", ["Foo Asia"])], [("Foo.id", "20261201080000", "Berita Pagi")])
        src_b = _xmltv([("Foo.id", ["Foo"])], [("Foo.id", "20261201100000", "Foo Asia")])
        stats, root, _ = self.generate(_playlist([("Foo.id", "Foo HD")]), [src_a, src_b])
        titles = [p.findtext("title") for p in root.findall("programme")]
        self.assertEqual(titles, ["Berita Pagi"])
        self.assertEqual(stats["bad_programme_titles_filtered_after_merge"], 1)
        self.assertEqual(stats["audit_bad_programme_titles"], 0)

    def test_bad_title_audit_only_warns(self):
        src = _xmltv([("Foo.id", ["Foo"])], [("Foo.id", "20261201080000", "Berita")])
        real_audit = g.audit_epg

        def fake_audit(root, playlist_channels):
            stats = real_audit(root, playlist_channels)
            stats["audit_bad_programme_titles"] = 3
            return stats

        with mock.patch.object(g, "audit_epg", side_effect=fake_audit):
            stats, _, out = self.generate(_playlist([("Foo.id", "Foo")]), [src])
        self.assertEqual(stats["audit_bad_programme_titles"], 3)
        self.assertIn("WARNING", out)

    def test_structural_audit_still_fails(self):
        src = _xmltv([("Foo.id", ["Foo"])], [("Foo.id", "20261201080000", "Berita")])
        real_audit = g.audit_epg

        def fake_audit(root, playlist_channels):
            stats = real_audit(root, playlist_channels)
            stats["audit_missing_channels"] = 1
            return stats

        with mock.patch.object(g, "audit_epg", side_effect=fake_audit):
            with self.assertRaises(RuntimeError):
                self.generate(_playlist([("Foo.id", "Foo")]), [src])


class NameFallbackTest(GenerateMixin, unittest.TestCase):
    def setUp(self):
        self.src = {
            "FooTV.id": ET.fromstring('<channel id="FooTV.id"><display-name>Foo TV</display-name></channel>'),
            "Dup1": ET.fromstring('<channel id="Dup1"><display-name>Dup News</display-name></channel>'),
            "Dup2": ET.fromstring('<channel id="Dup2"><display-name>DUP NEWS HD</display-name></channel>'),
            "Ch 5": ET.fromstring('<channel id="Ch 5"><display-name>Channel 5</display-name></channel>'),
            "Empty.id": ET.fromstring('<channel id="Empty.id"><display-name>Empty TV</display-name></channel>'),
            "611": ET.fromstring('<channel id="611"><display-name>CNA</display-name></channel>'),
            "Bar.id": ET.fromstring('<channel id="Bar.id"><display-name>Bar</display-name></channel>'),
        }
        prog = [ET.Element("programme")]
        self.progs = {cid: prog for cid in self.src if cid != "Empty.id"}
        self.index = g.build_name_index(self.src, self.progs)

    def fb(self, tvg_id, name):
        return g.find_fallback_source(tvg_id, _info(tvg_id, name), self.src, self.index)

    def test_normalize_channel_name(self):
        self.assertEqual(g.normalize_channel_name("Foo TV HD"), "footv")
        self.assertEqual(g.normalize_channel_name("Foo-TV (Vision+) [Alt 2]"), "footv")
        self.assertEqual(g.normalize_channel_name("FOO TV FHD"), "footv")
        self.assertEqual(g.normalize_channel_name("Foo TV 4K"), "footv")
        self.assertEqual(g.normalize_channel_name("Pokémon"), "pokémon")

    def test_unique_name_matches(self):
        self.assertEqual(self.fb("auto.foo.tv", "Foo TV HD"), "FooTV.id")

    def test_ambiguous_name_not_matched(self):
        self.assertIsNone(self.fb("auto.dup", "Dup News"))

    def test_source_without_programmes_ignored(self):
        self.assertIsNone(self.fb("auto.empty", "Empty TV"))

    def test_other_country_feed_not_matched(self):
        # "Channel 5 (Thailand)" bukan Channel 5 Singapura.
        self.assertIsNone(self.fb("Channel5.th@SD", "Channel 5 (Thailand)"))
        self.assertEqual(self.fb("auto.ch5", "Channel 5"), "Ch 5")

    def test_short_names_skipped(self):
        self.assertIsNone(self.fb("auto.x", "TV"))

    def test_quality_feed_suffix_uses_base_id(self):
        self.assertEqual(self.fb("Bar.id@SD", "Something Else"), "Bar.id")

    def test_numeric_exact_id_requires_same_name(self):
        self.assertFalse(g._exact_id_ok("611", _info("611", "TVRI Sulteng"), self.src))
        self.assertTrue(g._exact_id_ok("611", _info("611", "CNA"), self.src))
        self.assertTrue(g._exact_id_ok("Bar.id", _info("Bar.id", "Anything"), self.src))

    def test_stale_tvri_keys_fixed(self):
        for key in ("auto.tvri.aceh", "auto.tvri.papua", "596", "611"):
            self.assertEqual(g.MANUAL_ID_MAP[key], "TVRI.id")

    def test_end_to_end_name_fallback(self):
        src = _xmltv([("FooTV.id", ["Foo TV"]), ("611", ["CNA"])],
                     [("FooTV.id", "20261201080000", "Kuis Pagi"),
                      ("611", "20261201080000", "Singapore Tonight")])
        stats, root, _ = self.generate(
            _playlist([("auto.foo.tv", "Foo TV HD"), ("611", "TVRI Sulteng")]), [src])
        by_ch = {}
        for p in root.findall("programme"):
            by_ch.setdefault(p.get("channel"), []).append(p.findtext("title"))
        self.assertEqual(by_ch["auto.foo.tv"], ["Kuis Pagi"])
        # 611 dipetakan ke TVRI.id (tidak ada di sumber) -> placeholder, BUKAN CNA.
        self.assertNotIn("Singapore Tonight", by_ch["611"])
        self.assertEqual(stats["name_or_feed_matched"], 1)


if __name__ == "__main__":
    unittest.main()
