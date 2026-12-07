#!/usr/bin/env python3
"""Uji pelabelan ulang judul generik di generate_epg.py.

Sumber EPG sering menulis judul slot sebagai nama kanal (mis. 121 slot SCTV
bertuliskan "SCTV"). Judul itu tidak boleh dibuang — jadwal jadi bolong dan
pemain menampilkan "tidak ada teleguide". Semua judul generik harus dilabeli
ulang jadi "Program <kanal>" dengan jam tayang tetap dari sumber.
"""
from __future__ import annotations

import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from generate_epg import _parse_xmltv_file  # noqa: E402

XML = """<?xml version="1.0" encoding="UTF-8"?>
<tv>
  <channel id="SCTV.id"><display-name>SCTV</display-name></channel>
  <programme start="20261207013000 +0700" stop="20261207030000 +0700" channel="SCTV.id">
    <title lang="id">Sinema Malam</title>
  </programme>
  <programme start="20261207030000 +0700" stop="20261207040000 +0700" channel="SCTV.id">
    <title lang="id">SCTV</title>
  </programme>
  <programme start="20261207040000 +0700" stop="20261207050000 +0700" channel="SCTV.id">
    <title lang="id">SCTV SCTV SCTV</title>
  </programme>
  <programme start="20261207050000 +0700" stop="20261207060000 +0700" channel="SCTV.id"/>
</tv>
"""


class TestRelabelGenericTitles(unittest.TestCase):
    def setUp(self):
        f = tempfile.NamedTemporaryFile("w", suffix=".xml", delete=False, encoding="utf-8")
        f.write(XML)
        f.close()
        self.path = Path(f.name)

    def tearDown(self):
        self.path.unlink(missing_ok=True)

    def test_semua_programme_pertahanan(self):
        """121-slot SCTV bertitle nama kanal tidak boleh hilang dari jadwal."""
        _, progs, bad = _parse_xmltv_file(self.path)
        self.assertEqual(len(progs.get("SCTV.id", [])), 4)
        self.assertEqual(bad, 0)

    def test_judul_asli_tetap(self):
        _, progs, _ = _parse_xmltv_file(self.path)
        t = progs["SCTV.id"][0].find("title").text
        self.assertEqual(t, "Sinema Malam")

    def test_judul_nama_kanal_direlabel(self):
        _, progs, _ = _parse_xmltv_file(self.path)
        self.assertEqual(progs["SCTV.id"][1].find("title").text, "Program SCTV")
        self.assertEqual(progs["SCTV.id"][2].find("title").text, "Program SCTV")

    def test_tanpa_elemen_title_juga_direlabel(self):
        _, progs, _ = _parse_xmltv_file(self.path)
        el = progs["SCTV.id"][3].find("title")
        self.assertIsNotNone(el)
        self.assertEqual(el.text, "Program SCTV")


if __name__ == "__main__":
    unittest.main()
