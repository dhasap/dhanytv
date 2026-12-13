#!/usr/bin/env python3
"""Uji perbaikan bug merge/cleanup (tanpa jaringan).

Jalankan: python3 -m unittest discover -s update-script/tests
"""
from __future__ import annotations

import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import cleanup_playlist as C  # noqa: E402
import merge_astatv as A  # noqa: E402
import merge_extra as X  # noqa: E402
import merge_international as I  # noqa: E402
import merge_source as S  # noqa: E402
import normalize_groups as N  # noqa: E402
import qc_strict as Q  # noqa: E402


def _entries(items):
    return [i for i in items if isinstance(i, C.Entry)]


def _clean(text: str):
    _header, items, _ = C.extract_items(text.splitlines())
    with redirect_stdout(io.StringIO()):
        cleaned, stats = C.clean_items(items, ())
    return cleaned, stats


class CleanupPriorityGroupCase(unittest.TestCase):
    """Fix 1: grup prioritas beda huruf besar/kecil tidak boleh hilang."""

    def test_group_case_variant_kept_and_prioritized(self):
        src = (
            "#EXTM3U\n"
            '#EXTINF:-1 tvg-id="a.x" group-title="Music",Alpha\n'
            "https://a.example/alpha.m3u8\n"
            '#EXTINF:-1 tvg-id="b.x" group-title="SPORTS",Beta\n'
            "https://b.example/beta.m3u8\n"
            '#EXTINF:-1 tvg-id="c.x" group-title="sports",Gamma\n'
            "https://c.example/gamma.m3u8\n"
            '#EXTINF:-1 tvg-id="d.x" group-title="Indonesia Channels",Delta\n'
            "https://d.example/delta.m3u8\n"
        )
        cleaned, _ = _clean(src)
        names = [e.name for e in _entries(cleaned)]
        self.assertEqual(sorted(names), ["Alpha", "Beta", "Delta", "Gamma"])
        # Indonesia Channels dulu, lalu Sports (urutan internal tetap), lalu sisanya.
        self.assertEqual(names, ["Delta", "Beta", "Gamma", "Alpha"])


class CleanupFallbackNoComma(unittest.TestCase):
    """Fix 2: #EXTINF tanpa koma + 2 URL tidak boleh ValueError."""

    def test_no_comma_multi_url(self):
        src = (
            "#EXTM3U\n"
            '#EXTINF:-1 tvg-id="nc.x" group-title="Music"\n'
            "https://a.example/one.m3u8\n"
            "https://a.example/two.m3u8\n"
        )
        cleaned, stats = _clean(src)
        ents = _entries(cleaned)
        self.assertEqual(len(ents), 2)
        self.assertEqual(stats["fallback_entries_created"], 1)
        self.assertTrue(ents[1].extinf.endswith(",(Alt 2)"))

    def test_with_comma_still_labeled(self):
        src = (
            "#EXTM3U\n"
            '#EXTINF:-1 tvg-id="wc.x" group-title="Music",Chan\n'
            "https://a.example/one.m3u8\n"
            "https://a.example/two.m3u8\n"
        )
        cleaned, _ = _clean(src)
        self.assertEqual([e.name for e in _entries(cleaned)], ["Chan", "Chan (Alt 2)"])


class OrphanExtinfProps(unittest.TestCase):
    """Fix 3: props milik #EXTINF tanpa URL tidak menempel ke channel berikutnya."""

    def test_props_after_orphan_not_carried_to_other_channel(self):
        lines = [
            "#EXTM3U",
            '#EXTINF:-1 tvg-id="x.x",Dropped',
            "#EXTVLCOPT:http-referrer=https://dropped.example/",
            '#EXTINF:-1 tvg-id="y.x",Next',
            "#EXTVLCOPT:http-referrer=https://next.example/",
            "https://next.example/y.m3u8",
        ]
        _h, items, stats = C.extract_items(lines)
        ents = _entries(items)
        self.assertEqual(len(ents), 1)
        self.assertEqual(ents[0].name, "Next")
        self.assertEqual(ents[0].props, ["#EXTVLCOPT:http-referrer=https://next.example/"])
        self.assertEqual(stats["orphan_props"], 1)

    def test_props_before_orphan_still_carried(self):
        lines = [
            "#EXTM3U",
            '#EXTINF:-1 tvg-id="w.x",Prev',
            "https://prev.example/w.m3u8",
            "#EXTVLCOPT:http-user-agent=UA-BEFORE",
            '#EXTINF:-1 tvg-id="x.x",Orphan',
            '#EXTINF:-1 tvg-id="y.x",Next',
            "https://next.example/y.m3u8",
        ]
        _h, items, _ = C.extract_items(lines)
        nxt = [e for e in _entries(items) if e.name == "Next"][0]
        self.assertIn("#EXTVLCOPT:http-user-agent=UA-BEFORE", nxt.props)

    def test_stray_duplicate_same_name_keeps_props(self):
        # EXTINF nyasar (nama sama) di atas blok props+EXTINF+URL asli.
        lines = [
            "#EXTM3U",
            '#EXTINF:-1 tvg-id="s.x",Same',
            "#EXTVLCOPT:http-referrer=https://same.example/",
            '#EXTINF:-1 tvg-id="s.x",Same',
            "https://same.example/s.m3u8",
        ]
        _h, items, _ = C.extract_items(lines)
        ents = _entries(items)
        self.assertEqual(len(ents), 1)
        self.assertIn("#EXTVLCOPT:http-referrer=https://same.example/", ents[0].props)

    def test_merge_source_drops_whole_trace_block(self):
        src = (
            "#EXTM3U\n"
            '#EXTINF:-1 tvg-id="a.x",Keep A\n'
            "#EXTVLCOPT:http-referrer=https://a.example/\n"
            "https://a.example/a.m3u8\n"
            '#EXTINF:-1 tvg-id="t.x",Traced\n'
            "#EXTVLCOPT:http-referrer=https://traced.example/\n"
            "#KODIPROP:inputstream.adaptive.manifest_type=hls\n"
            "https://tracehost.example/t.m3u8\n"
            '#EXTINF:-1 tvg-id="b.x",Keep B\n'
            "https://b.example/b.m3u8\n"
            '#EXTINF:-1 tvg-id="m.x",Multi\n'
            "https://tracehost.example/m1.m3u8\n"
            "https://m.example/m2.m3u8\n"
        )
        with tempfile.TemporaryDirectory() as d:
            sp, tp = Path(d) / "src.m3u", Path(d) / "dst.m3u"
            sp.write_text(src, encoding="utf-8")
            tp.write_text('#EXTM3U url-tvg="x"\n', encoding="utf-8")
            with redirect_stdout(io.StringIO()):
                stats = S.merge(sp, tp, sanitize_patterns=["tracehost.example"])
            out = tp.read_text(encoding="utf-8")
        self.assertEqual(stats["trace_removed"], 2)
        self.assertNotIn("Traced", out)
        self.assertNotIn("traced.example", out)
        self.assertNotIn("manifest_type=hls", out)
        # Backup URL milik channel yang sama -> channel tetap ada.
        self.assertIn(",Multi\nhttps://m.example/m2.m3u8", out)
        self.assertIn(",Keep B\nhttps://b.example/b.m3u8", out)
        # Hasilnya diparse cleanup tanpa props nyasar.
        _h, items, _ = C.extract_items(out.splitlines())
        by_name = {e.name: e for e in _entries(items)}
        self.assertEqual(by_name["Keep B"].props, [])
        self.assertEqual(sorted(by_name), ["Keep A", "Keep B", "Multi"])


class NormalizeGroupsBlocks(unittest.TestCase):
    """Fix 4/5: header asli dipertahankan, direktif di atas #EXTINF ikut bloknya."""

    def test_header_preserved(self):
        src = '#EXTM3U url-tvg="https://e.example/epg.xml"\n#EXTINF:-1 group-title="News",A\nhttps://a.example/a.m3u8\n'
        out, *_ = N.normalize(src, set(N.DROP_GROUPS_DEFAULT))
        self.assertTrue(out.startswith('#EXTM3U url-tvg="https://e.example/epg.xml"\n'))

    def test_leading_directives_kept_with_their_entry(self):
        src = (
            "#EXTM3U\n"
            "#KODIPROP:first=1\n"
            '#EXTINF:-1 group-title="News Channels",First\n'
            "https://a.example/1.m3u8\n"
            "#KODIPROP:junk=1\n"
            '#EXTINF:-1 group-title="1 bit.ly",Junk\n'
            "https://j.example/j.m3u8\n"
            "#EXTVLCOPT:http-referrer=https://third.example/\n"
            '#EXTINF:-1 group-title="Music",Third\n'
            "#EXTVLCOPT:http-user-agent=UA3\n"
            "https://t.example/3.m3u8\n"
        )
        out, stat_map, stat_drop, _ = N.normalize(src, set(N.DROP_GROUPS_DEFAULT))
        self.assertIn("#KODIPROP:first=1", out)
        self.assertIn('group-title="News"', out)
        self.assertNotIn("#KODIPROP:junk=1", out)
        self.assertNotIn("Junk", out)
        self.assertIn(
            "#EXTVLCOPT:http-referrer=https://third.example/\n"
            '#EXTINF:-1 group-title="Music",Third\n'
            "#EXTVLCOPT:http-user-agent=UA3\n"
            "https://t.example/3.m3u8",
            out,
        )
        self.assertEqual(out.count("#EXTINF"), 2)
        # idempoten
        out2, *_ = N.normalize(out, set(N.DROP_GROUPS_DEFAULT))
        self.assertEqual(out, out2)

    def test_sports_indo_dropped_not_mapped(self):
        self.assertNotIn("Sports Indo", N.GROUP_MAP)
        src = '#EXTM3U\n#EXTINF:-1 group-title="Sports Indo",S\nhttps://s.example/s.m3u8\n'
        out, _m, stat_drop, _ = N.normalize(src, set(N.DROP_GROUPS_DEFAULT))
        self.assertNotIn("#EXTINF", out)
        self.assertEqual(stat_drop["grup sampah: Sports Indo"], 1)


class MergeExtraCurated(unittest.TestCase):
    """Fix 6: extra kurasi tetap disuntik walau URL sudah ada, urutan EXTINF->opsi->URL."""

    EXTRAS = (
        "# komentar\n"
        '#EXTINF:-1 tvg-id="cur.id" group-title="Indonesia Channels",Curated\n'
        "#EXTVLCOPT:http-referrer=https://cur.example/\n"
        "https://dup.example/live.m3u8\n"
    )

    def _run(self, target_text: str) -> tuple[str, dict]:
        with tempfile.TemporaryDirectory() as d:
            tp, ep = Path(d) / "t.m3u", Path(d) / "e.m3u"
            tp.write_text(target_text, encoding="utf-8")
            ep.write_text(self.EXTRAS, encoding="utf-8")
            res = X.inject(tp, ep)
            return tp.read_text(encoding="utf-8"), res

    def test_curated_injected_first_even_if_url_exists(self):
        target = (
            "#EXTM3U\n\n"
            '#EXTINF:-1 tvg-id="src.id" group-title="Music",Source Copy\n'
            "https://dup.example/live.m3u8\n"
        )
        out, res = self._run(target)
        self.assertEqual(res["added"], 1)
        self.assertLess(out.index("Curated"), out.index("Source Copy"))
        self.assertIn(
            '#EXTINF:-1 tvg-id="cur.id" group-title="Indonesia Channels",Curated\n'
            "#EXTVLCOPT:http-referrer=https://cur.example/\n"
            "https://dup.example/live.m3u8",
            out,
        )
        # cleanup menyimpan salinan kurasi, bukan salinan sumber.
        cleaned, _ = _clean(out)
        ents = _entries(cleaned)
        self.assertEqual([e.name for e in ents], ["Curated"])
        self.assertIn("#EXTVLCOPT:http-referrer=https://cur.example/", ents[0].props)

    def test_idempotent(self):
        out1, _ = self._run("#EXTM3U\n")
        with tempfile.TemporaryDirectory() as d:
            tp, ep = Path(d) / "t.m3u", Path(d) / "e.m3u"
            tp.write_text(out1, encoding="utf-8")
            ep.write_text(self.EXTRAS, encoding="utf-8")
            res = X.inject(tp, ep)
        self.assertEqual(res, {"added": 0, "skipped": 1})

    def test_international_format_order(self):
        ch = {"extinf": '#EXTINF:-1 tvg-id="i.x",Intl', "props": ["#EXTVLCOPT:http-referrer=https://r/"],
              "url": "https://i.example/i.m3u8"}
        out = I.format_group_entry(ch, "Canada")
        self.assertEqual(out.splitlines(), [
            '#EXTINF:-1 tvg-id="i.x" group-title="Canada",Intl',
            "#EXTVLCOPT:http-referrer=https://r/",
            "https://i.example/i.m3u8",
        ])


class MergeInternationalParse(unittest.TestCase):
    """Fix 7: parse_m3u berhenti di #EXTINF berikutnya, tanpa batas 4 baris."""

    def test_non_http_url_does_not_steal_next(self):
        lines = [
            "#EXTM3U",
            '#EXTINF:-1 tvg-id="r.x",Rtmp',
            "rtmp://r.example/live",
            '#EXTINF:-1 tvg-id="h.x",Http',
            "https://h.example/h.m3u8",
        ]
        chans = I.parse_m3u(lines)
        self.assertEqual([(c["name"], c["url"]) for c in chans],
                         [("Rtmp", "rtmp://r.example/live"), ("Http", "https://h.example/h.m3u8")])

    def test_urlless_entry_skipped(self):
        lines = [
            '#EXTINF:-1 tvg-id="n.x",NoUrl',
            "#EXTVLCOPT:http-referrer=https://n/",
            '#EXTINF:-1 tvg-id="h.x",Http',
            "https://h.example/h.m3u8",
        ]
        chans = I.parse_m3u(lines)
        self.assertEqual(len(chans), 1)
        self.assertEqual(chans[0]["name"], "Http")
        self.assertEqual(chans[0]["props"], [])

    def test_many_option_lines(self):
        opts = [f"#EXTVLCOPT:opt{i}=v" for i in range(6)]
        lines = ['#EXTINF:-1 tvg-id="m.x",Many', *opts, "", "https://m.example/m.m3u8"]
        chans = I.parse_m3u(lines)
        self.assertEqual(len(chans), 1)
        self.assertEqual(chans[0]["props"], opts)
        self.assertEqual(chans[0]["url"], "https://m.example/m.m3u8")


class QcStrictAndAstatv(unittest.TestCase):
    """Bug tambahan: qc_strict & merge_astatv."""

    def test_qc_parse_without_blank_separator(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "p.m3u"
            p.write_text('#EXTM3U\n#EXTINF:-1 tvg-id="a",A\nhttps://a/1\n#EXTINF:-1 tvg-id="b",B\nhttps://b/2\n',
                         encoding="utf-8")
            ents = Q.entries_of(p)
        self.assertEqual([(e["name"], e["url"]) for e in ents], [("A", "https://a/1"), ("B", "https://b/2")])

    def test_astatv_empty_norm_names_not_deduped_or_matched(self):
        playlist = (
            "#EXTM3U\n"
            '#EXTINF:-1 group-title="X",4K UHD\nhttps://u.example/4k.m3u8\n'
            '#EXTINF:-1 group-title="X",HD\nhttps://u.example/hd.m3u8\n'
        )
        api = {"channels": [{"id": 7, "name": "!!!", "verified": True, "stream": "https://astatv.karaa.web.id/api/s/7.m3u8"}]}
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "p.m3u"
            p.write_text(playlist, encoding="utf-8")
            argv = ["merge_astatv.py", str(p), "--prefer-astatv", "--no-add"]
            with mock.patch.object(A, "fetch", return_value=json.dumps(api)), \
                    mock.patch.object(sys, "argv", argv), redirect_stdout(io.StringIO()):
                A.main()
            out = p.read_text(encoding="utf-8")
        self.assertIn("https://u.example/4k.m3u8", out)
        self.assertIn("https://u.example/hd.m3u8", out)
        self.assertNotIn("astatv", out)


if __name__ == "__main__":
    unittest.main()
