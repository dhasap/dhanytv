#!/usr/bin/env python3
"""Generate dhanytv custom XMLTV EPG with multi-source fallback coverage.

Sources (in priority order for programme data):
  1. epgshare01.online — ID1, SG1, MY1, CA2, IT1, FR1, AE1, IN1, ALJAZEERA1
  2. open-epg.com — indonesia.xml
  3. AqFad2811/epg — indonesia.xml, astro.xml, singapore.xml, rtmklik.xml, unifitv.xml, epg.xml, sooka.xml
"""

from __future__ import annotations

import argparse
import copy
import gzip
import re
import unicodedata
import xml.etree.ElementTree as ET
from collections import OrderedDict, defaultdict
from dataclasses import dataclass
from datetime import datetime, time, timedelta, timezone
from pathlib import Path
from typing import Iterable

JAKARTA = timezone(timedelta(hours=7))
RE_ATTR = re.compile(r'([A-Za-z0-9_-]+)=\"([^\"]*)\"')

# Manual mapping: playlist tvg-id -> source_channel_id
# Used when exact match fails OR when source has better data under different ID.
MANUAL_ID_MAP: dict[str, str] = {
    # id astatv / varian id yang tidak dikenali sumber EPG
    "10": "GTV.id",
    "9": "MNCTV.id",
    "GTV.id@SD": "GTV.id",
    "MNCTV.id@SD": "MNCTV.id",
    # Sportstars (Indonesian sports)
    "Sportstars": "Sportstars.id",
    "Sportstars 2": "Sportstars2.id",
    "Sportstars 3": "Sportstars3.id",
    # International channels
    "Al Jazeera Arabic": "AL.Jazeera.in",
    "CNN International": "CNN.International.ae",
    "Animal Planet": "AnimalPlanet.id",
    "Aniplus": "ANIPLUS.HD.sg",
    "Cartoonito": "Cartoonito.fr",
    "Celestial Classic Movies": "Celestial.Classic.Movies.my",
    "CNBC Asia": "CNBCAsia",
    "Dragon TV": "Dragon.TV.Intl.sg",
    "FashionTV": "FashionTV.id",
    "HITSNow": "HITS.NOW.id",
    "NBA TV": "NBA.TV.Canada.HD.ca2",
    "RAI Italia": "Rai.Italia.ca2",
    "Russia Today": "Russia.Today..sg",
    "TRT World": "TRT.World.ae",
    "TSN1 HD.ca": "TSN.1.ca2",
    "TSN2 HD.ca": "TSN.2.ca2",
    "TSN3 HD.ca": "TSN.3.HD.ca2",
    "TSN4 HD.ca": "TSN.4.HD.ca2",
    "TSN5 HD.ca": "TSN.5.HD.ca2",
    "TV5Monde": "TV5.monde.fr",
    "TVBS News": "TVBS.News.sg",
    "Warner TV": "WarnerTV.id",
    "Uniques": "UNIQUES.id",
    "Moonbug": "Moonbug.id",
    # World Cup 2026 sports feeds -> real EPG from epgshare01 (PL1/CZ1)
    "TVP Sport.cz": "TVP.Sport.pl",
    "auto.joj.sport": "JOJ.\u0160PORT.cz",
    "auto.ct.sport": "\u010cT.sport.cz",
    # Champions TV
    "Champions.TV.1.id": "ChampionsTV1.id",
    "Champions.TV.2.id": "ChampionsTV2.id",
    "Champions.TV.3.id": "ChampionsTV3.id",
    "Champions.TV.5.id": "ChampionsTV5.id",
    "Champions.TV.6.id": "ChampionsTV6.id",
    # Indonesian channels from open-epg
    "Musik Indonesia": "MusikIndonesia.id",
    "CNBCIndonesia.id": "CNBCIndonesia.id",
    "CNNIndonesia.id": "cnn.indonesia",
    "DAAITV.id": "DAAITV.id",
    "GarudaTV.id": "GarudaTV.id",
    "NusantaraTV.id": "NusantaraTV.id",
    "RTV.id": "RTV.id",
    "HGTV.id": "HGTV",
    "Dunia Anak": "DuniaAnak.id",
    "Horee!": "HipHipHoree!.id",
    "BNChannel.id": "BNChannel.id",
    "MagnaChannel.id": "MagnaChannel.id",
    # HLS alternatives for DASH-only channels
    "TransTV.id.hls": "TransTV.id",
    "Trans7.id.hls": "Trans7.id",
    "MetroTV.id.hls": "MetroTV.id",
    "KompasTV.id.hls": "KompasTV.id",
    "tvOne.id.hls": "tvOne.id",
    "BandungTV.id.hls": "BandungTV.id",
    "Indosiar.id.hls": "Indosiar.id",
    "SCTV.id.hls": "SCTV.id",
    "JTV.id.hls": "JTV",
    "Antara.id.hls": "Antara.id",
    "ANTV.id.hls": "ANTV.id",
    "AllPlay Ent.hls": "AllPlay Ent",
    "BTV.id.hls": "BTV.id",
    "Bali TV.hls": "Bali TV",
    "CelebritiesTV.id.hls": "CelebritiesTV.id",
    "FoodTravel.id.hls": "FoodTravel.id",
    "GTV.id.hls": "GTV.id",
    "HanacarakaTV.id.hls": "HanacarakaTV.id",
    "IDX.id.hls": "IDX.id",
    "IMC.id.hls": "IMC.id",
    "JTV.hls": "JTV",
    "MDTV.id.hls": "MDTV.id",
    "MNCTV.id.hls": "MNCTV.id",
    "Moji.hls": "Moji",
    "RCTI.id.hls": "RCTI.id",
    "SindoNewsTV.id.hls": "SindoNewsTV.id",
    "VisionPrime.id.hls": "VisionPrime.id",
    "auto.sin.po.tv.hls": "auto.sin.po.tv",
    # open-epg.com ID mismatches
    "Moji": "mOji.id",
    "Moji.2": "mOji.id",
    "Antara.id": "AntaraTV.id",
    "Channel Jowo": "ChannelJowo.id",
    "Jawapos TV": "JawaPosTV.id",
    "JawaposTV.Jakarta.id": "JawaPosTV.id",
    "JawaposTV.Madiun.id": "JawaPosTV.id",
    # Fallback stream variants (Alt 2/3, non-V+, DASH)
    "RCTI.id.2": "RCTI.id",
    "Indosiar.id.2": "Indosiar.id",
    "SCTV.id.2": "SCTV.id",
    "MDTV.id.2": "MDTV.id",
    "401.2": "401",
    "AXN.id.2": "AXN.id",
    "FashionTV.Alt2": "FashionTV",
    "FightSports.id.Alt2": "FightSports.id",
    "Nickelodeon.id.2": "Nickelodeon.id",
    "NusantaraTV.id.2": "NusantaraTV.id",
    "SPOTV.id.2": "SPOTV.id",
    "Sportstars.Alt2": "Sportstars",
    "Sportstars2.Alt2": "Sportstars2.id",
    "beInSports2.au": "beInSports2.id",
    "auto.tnt.sport.1.Alt2": "auto.tnt.sport.1",
    "auto.tnt.sport.2.Alt2": "auto.tnt.sport.2",
    "auto.tnt.sport.3.Alt2": "auto.tnt.sport.3",
    "TSN1.Alt2.ca": "TSN.1.ca2",
    "TSN1.Alt3.ca": "TSN.1.ca2",
    "TSN2.Alt2.ca": "TSN.2.ca2",
    "TSN2.Alt3.ca": "TSN.2.ca2",
    "TSN3.Alt2.ca": "TSN.3.HD.ca2",
    "TSN3.Alt3.ca": "TSN.3.HD.ca2",
    "TSN4.Alt2.ca": "TSN.4.HD.ca2",
    "TSN4.Alt3.ca": "TSN.4.HD.ca2",
    "TSN5.Alt2.ca": "TSN.5.HD.ca2",
    "TSN5.Alt3.ca": "TSN.5.HD.ca2",
    # Source tvg-ids -> EPG source IDs
    "RCTI": "RCTI.id",
    "MNCTV": "MNCTV.id",
    "GTV": "GTV.id",
    "Indosiar": "Indosiar.id",
    "SCTV": "SCTV.id",
    "TransTV": "TransTV.id",
    "Trans7": "Trans7.id",
    "MDTV": "MDTV.id",
    "Kompas TV": "KompasTV.id",
    "Metro TV": "MetroTV.id",
    "TVOne": "tvOne.id",
    "SindoNews": "SindoNewsTV.id",
    "BTV": "BTV.id",
    "IDX Channel": "IDX.id",
    "DAAI TV": "DAAITV.id",
    "RTV": "RTV.id",
    "Garuda TV": "GarudaTV.id",
    "Nusantara TV": "NusantaraTV.id",
    "Magna Channel": "MagnaChannel.id",
    "VisionPrime": "VisionPrime.id",
    "Entertainment": "Ent.id",
    "Food Travel": "FoodTravel.id",
    "Celebrities TV": "CelebritiesTV.id",
    "Hanacaraka TV": "HanacarakaTV.id",
    "IMC": "IMC.id",
    "TVRI": "TVRI.id",
    "CNN Indonesia": "CNNIndonesia.id",
    "CNBC Indonesia": "CNBCIndonesia.id",
    "JakTV.id": "JakTV.id",
    # TVRI regional channels (all share TVRI.id EPG)
    "TVRI.Aceh.id": "TVRI.id",
    "TVRI.BangkaBelitung.id": "TVRI.id",
    "TVRI.Bengkulu.id": "TVRI.id",
    "TVRI.Jambi.id": "TVRI.id",
    "TVRI.Lampung.id": "TVRI.id",
    "TVRI.JawaBarat.id": "TVRI.id",
    "TVRI.JawaTengah.id": "TVRI.id",
    "TVRI.JawaTimur.id": "TVRI.id",
    "TVRI.KalimantanBarat.id": "TVRI.id",
    "TVRI.KalimantanSelatan.id": "TVRI.id",
    "TVRI.KalimantanTengah.id": "TVRI.id",
    "TVRI.KalimantanTimur.id": "TVRI.id",
    "TVRI.Gorontalo.id": "TVRI.id",
    "TVRI.SulawesiBarat.id": "TVRI.id",
    "TVRI.SulawesiSelatan.id": "TVRI.id",
    "TVRI.SulawesiTengah.id": "TVRI.id",
    "TVRI.SulawesiTenggara.id": "TVRI.id",
    "TVRI.SulawesiUtara.id": "TVRI.id",
    "TVRI.Bali.id": "TVRI.id",
    "TVRI.NTT.id": "TVRI.id",
    "TVRI.Papua.id": "TVRI.id",
    # id TVRI daerah yang dipakai playlist sekarang (auto.* / id astatv);
    # kunci TVRI.<Daerah>.id di atas sudah tidak muncul di dhanytv.m3u.
    "auto.tvri.aceh": "TVRI.id",
    "auto.tvri.bali": "TVRI.id",
    "auto.tvri.bengkulu": "TVRI.id",
    "auto.tvri.gorontalo": "TVRI.id",
    "auto.tvri.jambi": "TVRI.id",
    "auto.tvri.lampung": "TVRI.id",
    "auto.tvri.papua": "TVRI.id",
    "593": "TVRI.id",   # TVRI Babel (Bangka Belitung)
    "596": "TVRI.id",   # TVRI Jabar
    "598": "TVRI.id",   # TVRI Jateng
    "599": "TVRI.id",   # TVRI Jatim
    "600": "TVRI.id",   # TVRI Kalbar
    "601": "TVRI.id",   # TVRI Kalsel
    "602": "TVRI.id",   # TVRI Kalteng
    "603": "TVRI.id",   # TVRI Kaltim
    "607": "TVRI.id",   # TVRI NTT
    "610": "TVRI.id",   # TVRI Sulbar
    "588": "TVRI.id",   # TVRI Sulsel
    "611": "TVRI.id",   # TVRI Sulteng
    "612": "TVRI.id",   # TVRI Sultra
    "613": "TVRI.id",   # TVRI Sulut
    # beInSports variants
    "beInSports1.au": "beInSports1.id",
    "beInSportsHD.id": "beInSports1.id",
    "beInSports3.au": "beInSports3.id",
    "beInSportsHD3.id": "beInSports3.id",
    # Indian channels
    "&Pictures HD": "And.Pictures.HD.in",
    "&TV HD": "Anand.TV.in",
    # epgshare01 extras
    "Al Quran Al Kareem": "Al.Quran.Al.Kareem.id",
    "auto.spotv.now": "SPOTV.id",
    "auto.first.lifestyle": "LIFE.id",
    "auto.citra.entertainment": "Entertainment.id",
    "auto.muslim.tv": "Muslim.TV.id",
    "auto.brtv": "BRTV.International.sg",
    "auto.sin.po.tv": "SinpoTV.id",
    "auto.sin.po.tv.2": "SinpoTV.id",
    "auto.prambors": "Prambors.id",
    "auto.dmi.tv": "DMITV.id",
    "auto.bioskop.indonesia": "BioskopIndonesia.id",
    "auto.mnx": "MNX.HD.in",
    "auto.tbnasia": "TBNAsia.id",
    # AqFad epg.xml / sooka.xml
    "AstroAwani.my": "AstroAwani",
    "auto.aura": "AstroAura",
    "auto.big.stories": "WeDoTVBigStories",
    "auto.drama.hotpot": "DramaHotpot",
    "auto.filem.mantap": "FilemMantap",
    "auto.lawak.sentral": "LawakSentral",
    "auto.oh.my.ceria": "OhMyCeria",
    "auto.tvbs.asia": "TVBSAsia",
    "auto.tvb.xing.he": "TVBXingHe",
    "凤凰资讯": "PhoenixInfoNews",
    "凤凰中文": "PhoenixChinese",
    "凤凰香港": "PhoenixHongkong",
    # BBC News
    "BBC News": "BBC.World.News.id",
    "EWTN": "EWTN",
    # Additional channels from open-epg
    "Bali TV": "Bali.TV.id",
    "BandungTV.id": "BandungTV.id",
    "Citra Dangdut": "CitraDangdut.id",
    "CitraMuslim.id": "CitraMuslim.id",
    "JTV": "JTV.id",
    "Jogja TV": "JogjaTV.id",
    "Mentari TV": "MentariTV.id",
    "Music TV": "MusicTV.id",
    "Mykidz": "MyKidz.id",
    "Thrill": "Thrill.id",
    "Shenzen": "Shenzen.id",
    "Hunan TV": "Hunan.TV.fr",
    "Zhejiang": "ZhejiangInt.id",
    "Food Network (HD).sg": "Food.Network.ca2",
    "Dens ShowBiz": "DensShowbiz.id",
    "AllPlay Ent": "AllPlay.Ent.id",
    # Auto.* channels
    "auto.banjartv": "BanjarTV.id",
    "auto.banjar.tv": "BanjarTV.id",
    "auto.lingkar.tv": "LingkarTV.id",
    "auto.lingkartv": "LingkarTV.id",
    "auto.bantentv": "BantenTV.id",
    "auto.banten.tv": "BantenTV.id",
    "auto.jtv.kediri": "JTVKediri.id",
    "auto.surabaya.tv": "SurabayaTV.id",
    "auto.smtv.sumedang": "SMTVSumedang.id",
    "auto.staratv.cianjur": "StarATVCianjur.id",
    "auto.staratv.malang": "StarATVMalang.id",
    "auto.staratv.sumedang": "StarATVSumedang.id",
    "auto.timor.tv": "TimorTV.id",
    "auto.pon.tv": "PontianakTV.id",
    "auto.salira.tv": "SaliraTV.id",
    "auto.sampit.tv": "SampitTV.id",
    "auto.tv.tabalong": "TVTabalong.id",
    "tv.tabalong": "TVTabalong.id",
    "auto.kawanua.tv": "KawanuaTV.id",
    "auto.dhoho.tv.kediri": "DhohoTVKediri.id",
    "auto.kilisuci.tv.kediri": "KilisuciTVKediri.id",
    "auto.jitv.jogja": "JITVJogja.id",
    "auto.dmtv.malang": "DMTVMalang.id",
    "auto.sultra.tv": "SultraTV.id",
    "auto.radar.tasikmalaya.tv": "RadarTasikmalayaTV.id",
    "radar.tasikmalaya.tv": "RadarTasikmalayaTV.id",
    "auto.bungo.tv": "BungoTV.id",
    "auto.davikatv.lampung": "DavikaTVLampung.id",
    "auto.carubantv": "CarubanTV.id",
    "auto.banyumastv": "BanyumasTV.id",
    "auto.tv9.nu": "TV9NU.id",
}


@dataclass
class PlaylistChannel:
    tvg_id: str
    name: str
    logo: str = ""
    group: str = ""


EPG_ID_SUFFIXES = (
    ".ca2", ".id", ".my", ".sg", ".ca", ".fr", ".ae", ".in", ".uk",
    ".au", ".us", ".de", ".it", ".es", ".br", ".mx", ".ar", ".co",
)


def _strip_epg_suffixes(label: str) -> str:
    """Remove common country/feed suffixes from EPG ids/display names."""
    value = label.strip().strip(" ._-\t\r\n")
    changed = True
    while changed and value:
        changed = False
        lower = value.casefold()
        for suffix in EPG_ID_SUFFIXES:
            if lower.endswith(suffix):
                value = value[: -len(suffix)].strip().strip(" ._-")
                changed = True
                break
    return value


GENERIC_BAD_PROGRAMME_TITLES = frozenset({
    "",
    "no information",
    "no information available",
    "no programme information available",
    "no program information available",
    "programme information unavailable",
    "program information unavailable",
    "information unavailable",
    "informasi tidak tersedia",
    "tidak ada informasi",
    "jadwal tidak tersedia",
    "to be announced",
    "tba",
    "n/a",
})


def _normalize_programme_label(label: str) -> str:
    """Normalize channel/programme labels for reliable bad-title matching."""
    value = re.sub(r"\s+", " ", (label or "").strip())
    # Generated duplicate display names look like "RCTI (RCTI.id.2)".  For the
    # bad-title audit, the base channel name is what matters.
    value = re.sub(r"\s+\([^)]*\)\s*$", "", value)
    value = _strip_epg_suffixes(value)
    # Treat "Metro TV", "MetroTV" and "Metro.TV.id" as the same label.
    return re.sub(r"[^0-9a-z]+", "", value.casefold())


def _is_generic_bad_programme_title(title: str) -> bool:
    """True when upstream emits an empty/no-info programme title."""
    value = re.sub(r"\s+", " ", (title or "").strip()).casefold().strip(" .:-")
    return value in GENERIC_BAD_PROGRAMME_TITLES


def _channel_title_keys(cid: str, display_names: Iterable[str]) -> set[str]:
    """Return normalized labels that should never appear as programme titles."""
    raw_values: set[str] = {cid}
    raw_values.update(name for name in display_names if name)

    variants: set[str] = set()
    for raw in raw_values:
        raw = raw.strip()
        if not raw:
            continue
        stripped = _strip_epg_suffixes(raw)
        variants.update({raw, stripped})
        # EPG ids often use dots where playlist/display names use spaces.
        variants.update({raw.replace(".", " "), stripped.replace(".", " ")})

    return {key for key in (_normalize_programme_label(v) for v in variants) if key}


def _is_bad_programme_title(title: str, cid: str, channel_title_keys: dict[str, set[str]]) -> bool:
    """True when the programme title is just the channel name (bad EPG data)."""
    key = _normalize_programme_label(title)
    if not key:
        return False
    keys = channel_title_keys.get(cid, set())
    if key in keys:
        return True

    # Some upstream feeds expose a whole day as repeated channel-name titles.
    # Depending on the source/player this can appear as a single title such as
    # "RCTI RCTI RCTI" (normalized to "rctirctircti").  Treat exact repeated
    # channel-name chunks as the same bad-data class, while leaving real titles
    # that merely contain the channel name untouched.
    for channel_key in keys:
        if len(channel_key) < 2 or len(key) <= len(channel_key):
            continue
        if len(key) % len(channel_key) == 0 and key == channel_key * (len(key) // len(channel_key)):
            return True
    return False


def xmltv_time(dt: datetime) -> str:
    return dt.astimezone(JAKARTA).strftime("%Y%m%d%H%M%S +0700")


def parse_xmltv_time(value: str | None) -> datetime | None:
    """Parse an XMLTV timestamp with its offset. Returns None when malformed."""
    m = re.match(r"^(\d{14})(?:\s*([+-]\d{4}))?$", (value or "").strip())
    if not m:
        return None
    try:
        base = datetime.strptime(m.group(1), "%Y%m%d%H%M%S")
    except ValueError:
        return None
    off = m.group(2) or "+0000"
    delta = timedelta(hours=int(off[1:3]), minutes=int(off[3:5]))
    if off[0] == "-":
        delta = -delta
    return (base - delta).replace(tzinfo=timezone.utc)


def parse_playlist(path: Path) -> OrderedDict[str, PlaylistChannel]:
    channels: OrderedDict[str, PlaylistChannel] = OrderedDict()
    used_auto = 0

    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        line = line.strip()
        if not line.startswith("#EXTINF"):
            continue

        attrs = dict(RE_ATTR.findall(line))
        name = line.rsplit(",", 1)[1].strip() if "," in line else attrs.get("tvg-name", "Channel").strip()
        tvg_id = attrs.get("tvg-id", "").strip()
        if not tvg_id:
            used_auto += 1
            tvg_id = f"auto.channel.{used_auto}"
        if tvg_id not in channels:
            channels[tvg_id] = PlaylistChannel(
                tvg_id=tvg_id,
                name=attrs.get("tvg-name", "").strip() or name or tvg_id,
                logo=attrs.get("tvg-logo", "").strip(),
                group=attrs.get("group-title", "").strip(),
            )
        else:
            if not channels[tvg_id].logo and attrs.get("tvg-logo"):
                channels[tvg_id].logo = attrs["tvg-logo"].strip()
            if not channels[tvg_id].group and attrs.get("group-title"):
                channels[tvg_id].group = attrs["group-title"].strip()

    return channels


def _parse_xmltv_file(path: Path) -> tuple[dict[str, ET.Element], dict[str, list[ET.Element]], int]:
    if not path.exists() or path.stat().st_size == 0:
        return {}, {}, 0

    try:
        if path.suffix == '.gz':
            with gzip.open(path, 'rt', encoding='utf-8', errors='replace') as f:
                root = ET.parse(f).getroot()
        else:
            root = ET.parse(path).getroot()
    except Exception as exc:
        print(f"WARNING: gagal parse {path}: {exc}")
        return {}, {}, 0

    channels: dict[str, ET.Element] = {}
    programmes: dict[str, list[ET.Element]] = defaultdict(list)

    for channel in root.findall("channel"):
        cid = channel.get("id", "").strip()
        if cid and cid not in channels:
            channels[cid] = channel

    # Build channel name lookup for filtering bad programmes. Some upstream EPG
    # files contain schedules where every programme title is just the channel
    # name (e.g. RCTI/RCTI/RCTI). Those rows are worse than placeholders because
    # players render them as nonsense instead of real show names.
    channel_title_keys: dict[str, set[str]] = {}
    for channel in root.findall("channel"):
        cid = channel.get("id", "").strip()
        if cid:
            names = [dn.text or "" for dn in channel.findall("display-name")]
            channel_title_keys[cid] = _channel_title_keys(cid, names)

    filtered_bad_titles = 0
    relabeled_generic = 0
    # Nama tampilan per channel untuk pelabelan ulang judul generik.
    channel_display: dict[str, str] = {}
    for channel in root.findall("channel"):
        cid = channel.get("id", "").strip()
        if not cid or cid in channel_display:
            continue
        names = [dn.text or "" for dn in channel.findall("display-name")]
        channel_display[cid] = next((n.strip() for n in names if n and n.strip()), cid)

    for programme in root.findall("programme"):
        cid = programme.get("channel", "").strip()
        if not cid:
            continue
        title_el = programme.find("title")
        title = title_el.text if title_el is not None else ""
        if _is_generic_bad_programme_title(title) or _is_bad_programme_title(title, cid, channel_title_keys):
            # Judul "hanya nama kanal" (mis. 121 slot SCTV bertuliskan "SCTV")
            # tidak dibuang: membuangnya membuat jadwal bolong sehingga pemain
            # menampilkan "tidak ada teleguide" padahal sumber punya datanya.
            # Beri label jujur dengan jam tayang tetap dari sumber.
            label = channel_display.get(cid) or cid
            if title_el is None:
                title_el = ET.SubElement(programme, "title")
                title_el.set("lang", "id")
            title_el.text = f"Program {label}"
            relabeled_generic += 1
        programmes[cid].append(programme)

    if filtered_bad_titles:
        print(f"INFO: filtered {filtered_bad_titles} bad programme titles from {path}")
    if relabeled_generic:
        print(f"INFO: relabeled {relabeled_generic} channel-name titles as 'Program <kanal>' ({path})")
    return channels, programmes, filtered_bad_titles


def read_sources(paths: Iterable[Path]) -> tuple[dict[str, ET.Element], dict[str, list[ET.Element]], int, int]:
    source_channels: dict[str, ET.Element] = {}
    source_programmes: dict[str, list[ET.Element]] = defaultdict(list)
    parsed = 0
    filtered_bad_titles = 0

    for path in paths:
        chs, progs, bad_count = _parse_xmltv_file(path)
        filtered_bad_titles += bad_count
        if chs:
            parsed += 1
            for cid, ch in chs.items():
                if cid not in source_channels:
                    source_channels[cid] = ch
            for cid, prog_list in progs.items():
                source_programmes[cid].extend(prog_list)

    return source_channels, source_programmes, parsed, filtered_bad_titles


def make_channel_element(info: PlaylistChannel) -> ET.Element:
    channel = ET.Element("channel", {"id": info.tvg_id})
    display = ET.SubElement(channel, "display-name", {"lang": "id"})
    display.text = info.name or info.tvg_id
    if info.logo:
        ET.SubElement(channel, "icon", {"src": info.logo})
    url = ET.SubElement(channel, "url")
    url.text = "https://github.com/dhasap/dhanytv"
    return channel


def ensure_source_channel_metadata(channel: ET.Element, info: PlaylistChannel) -> ET.Element:
    channel = copy.deepcopy(channel)
    if info.logo and channel.find("icon") is None:
        ET.SubElement(channel, "icon", {"src": info.logo})
    if channel.find("display-name") is None:
        display = ET.SubElement(channel, "display-name", {"lang": "id"})
        display.text = info.name or info.tvg_id
    return channel


def make_placeholder_programmes(tvg_id: str, days_back: int = 1, days_forward: int = 3) -> list[ET.Element]:
    today = datetime.now(JAKARTA).date()
    programmes: list[ET.Element] = []
    for offset in range(-days_back, days_forward + 1):
        day = today + timedelta(days=offset)
        start = datetime.combine(day, time.min, tzinfo=JAKARTA)
        stop = start + timedelta(days=1)
        programme = ET.Element(
            "programme",
            {
                "start": xmltv_time(start),
                "stop": xmltv_time(stop),
                "channel": tvg_id,
            },
        )
        title = ET.SubElement(programme, "title", {"lang": "id"})
        title.text = "Jadwal belum tersedia"
        desc = ET.SubElement(programme, "desc", {"lang": "id"})
        desc.text = "EPG asli belum tersedia untuk channel ini. Channel dibuat agar tetap terbaca oleh IPTV player."
        programmes.append(programme)
    return programmes


_NAME_QUALITY_RE = re.compile(r"\b(?:fhd|uhd|hd|sd|4k|8k)\b")
_QUALITY_FEED_RE = re.compile(r"@(?:sd|hd|fhd|uhd|4k)$", re.I)
_COUNTRY_RE = re.compile(r"\.([a-z]{2})2?(?:@[^.@]*)?$", re.I)  # ".ca2" = epgshare CA2
MIN_NAME_KEY_LEN = 3


def normalize_channel_name(name: str) -> str:
    """Kunci nama kanal: huruf kecil, tanpa HD/FHD/SD/4K, akhiran (..)/[..], tanda baca."""
    value = unicodedata.normalize("NFKC", name or "").casefold()
    value = re.sub(r"\([^)]*\)|\[[^\]]*\]", " ", value)
    value = _NAME_QUALITY_RE.sub(" ", value)
    return re.sub(r"[\W_]+", "", value)


def _country_code(channel_id: str) -> str | None:
    if (channel_id or "").startswith("auto."):
        return None  # id buatan pipeline ("auto.ch5" bukan Swiss)
    m = _COUNTRY_RE.search(channel_id or "")
    if not m:
        return None
    code = m.group(1).lower()
    return None if code == "tv" else code  # "garuda.tv" bukan kode negara


def _source_name_keys(channel: ET.Element) -> set[str]:
    keys = set()
    for dn in channel.findall("display-name"):
        key = normalize_channel_name(_strip_epg_suffixes(dn.text or ""))
        if key:
            keys.add(key)
    return keys


def build_name_index(source_channels: dict[str, ET.Element],
                     source_programmes: dict[str, list[ET.Element]]) -> dict[str, set[str]]:
    """Nama tampilan sumber (dinormalisasi) -> id kanal sumber yang punya programme."""
    index: dict[str, set[str]] = defaultdict(set)
    for cid, channel in source_channels.items():
        if not source_programmes.get(cid):
            continue
        for key in _source_name_keys(channel):
            if len(key) >= MIN_NAME_KEY_LEN:
                index[key].add(cid)
    return index


def _exact_id_ok(tvg_id: str, info: PlaylistChannel,
                 source_channels: dict[str, ET.Element]) -> bool:
    """tvg-id sama persis dengan id sumber dan memang kanal yang sama.

    Id numerik bertabrakan antar penyedia (astatv 611 = TVRI Sulteng, unifitv
    611 = CNA), jadi id numerik hanya diterima bila namanya juga cocok.
    """
    if tvg_id not in source_channels:
        return False
    if not tvg_id.isdigit():
        return True
    return normalize_channel_name(info.name) in _source_name_keys(source_channels[tvg_id])


def find_fallback_source(tvg_id: str, info: PlaylistChannel,
                         source_channels: dict[str, ET.Element],
                         name_index: dict[str, set[str]]) -> str | None:
    """Cadangan konservatif saat tvg-id tidak cocok (manual/exact).

    1. tvg-id varian kualitas iptv-org ("X.id@SD") -> id dasar "X.id".
    2. Nama playlist yang dinormalisasi cocok dengan TEPAT SATU kanal sumber.
    """
    base = _QUALITY_FEED_RE.sub("", tvg_id)
    if base != tvg_id:
        mapped = MANUAL_ID_MAP.get(base)
        if mapped and mapped in source_channels:
            return mapped
        if base in source_channels:
            return base

    key = normalize_channel_name(info.name)
    if len(key) < MIN_NAME_KEY_LEN:
        return None
    candidates = name_index.get(key, set())
    if len(candidates) != 1:
        return None  # tidak ada / ambigu -> placeholder lebih aman
    cid = next(iter(candidates))
    if not _same_feed_region(tvg_id, cid):
        return None  # feed negara lain, jadwalnya beda
    return cid


# Sumber tanpa kode negara di id-nya (AqFad: Indonesia/Malaysia/Singapura)
# dianggap feed Asia Tenggara; feed pan-Asia di tiga negara ini sama.
ASIA_FEED_CODES = frozenset({"id", "my", "sg"})


def _same_feed_region(tvg_id: str, source_id: str) -> bool:
    """Tolak "Channel 5 (Thailand)" (Channel5.th) -> "Channel 5" Singapura."""
    playlist_cc = _country_code(tvg_id)
    if playlist_cc is None:
        return True  # id astatv/auto.* tidak membawa negara
    source_cc = _country_code(source_id)
    if playlist_cc in ASIA_FEED_CODES:
        return source_cc is None or source_cc in ASIA_FEED_CODES
    return source_cc == playlist_cc


def _resolve_channel(tvg_id: str, info: PlaylistChannel,
                     source_channels: dict[str, ET.Element],
                     fallback_id: str | None = None) -> ET.Element:
    """Find the best channel element for a playlist tvg-id."""
    # Priority 1: manual mapping (curated, higher quality)
    if tvg_id in MANUAL_ID_MAP:
        mapped_id = MANUAL_ID_MAP[tvg_id]
        if mapped_id in source_channels:
            ch = ensure_source_channel_metadata(source_channels[mapped_id], info)
            ch.set("id", tvg_id)
            return ch

    # Priority 2: exact match
    if _exact_id_ok(tvg_id, info, source_channels):
        return ensure_source_channel_metadata(source_channels[tvg_id], info)

    # Priority 3: name / feed fallback (see find_fallback_source)
    if fallback_id and fallback_id in source_channels:
        ch = ensure_source_channel_metadata(source_channels[fallback_id], info)
        ch.set("id", tvg_id)
        return ch

    # Priority 4: fallback placeholder
    return make_channel_element(info)


def _resolve_programmes(tvg_id: str,
                        source_programmes: dict[str, list[ET.Element]],
                        exact_ok: bool = True,
                        fallback_id: str | None = None) -> list[ET.Element]:
    """Get programmes for a playlist tvg-id, merging from multiple sources."""
    seen_starts: set[str] = set()
    merged: list[ET.Element] = []

    def _add_programmes(progs: list[ET.Element], remap_to: str | None = None):
        for prog in progs:
            prog_copy = copy.deepcopy(prog)
            if remap_to:
                prog_copy.set("channel", remap_to)
            start = prog_copy.get("start", "")
            # Sources label the same instant with different offsets (+0000 vs
            # +0700); dedupe on the resolved instant, not on the raw string.
            parsed = parse_xmltv_time(start)
            key = parsed.strftime("%Y%m%d%H%M%S") if parsed else start.strip()
            if key not in seen_starts:
                seen_starts.add(key)
                merged.append(prog_copy)

    # Priority 1: manual mapping (curated, higher quality)
    if tvg_id in MANUAL_ID_MAP:
        mapped_id = MANUAL_ID_MAP[tvg_id]
        mapped_progs = source_programmes.get(mapped_id, [])
        if mapped_progs:
            _add_programmes(mapped_progs, remap_to=tvg_id)

    # Priority 2: exact match (merge additional programmes)
    exact_progs = source_programmes.get(tvg_id, []) if exact_ok else []
    if exact_progs:
        _add_programmes(exact_progs)

    # Priority 3: name / feed fallback (only used when 1 and 2 found nothing)
    if not merged and fallback_id:
        _add_programmes(source_programmes.get(fallback_id, []), remap_to=tvg_id)

    return merged


def normalise_programme_window(programmes: list[ET.Element]) -> list[ET.Element]:
    """Sort by instant, drop zero/negative durations, trim overlaps, emit +0700."""
    rows: list[tuple[datetime, datetime, ET.Element]] = []
    for prog in programmes:
        start = parse_xmltv_time(prog.get("start"))
        stop = parse_xmltv_time(prog.get("stop"))
        if start is None or stop is None or stop <= start:
            continue
        rows.append((start, stop, prog))
    rows.sort(key=lambda row: (row[0], row[1]))
    out: list[ET.Element] = []
    last_stop: datetime | None = None
    for start, stop, prog in rows:
        if last_stop is not None and start < last_stop:
            if stop <= last_stop:
                continue  # fully covered by the previous programme
            start = last_stop
        prog.set("start", xmltv_time(start))
        prog.set("stop", xmltv_time(stop))
        out.append(prog)
        last_stop = stop
    return out


def _first_display_name(channel: ET.Element) -> str:
    display = channel.find("display-name")
    if display is not None and display.text and display.text.strip():
        return display.text.strip()
    return channel.get("id", "").strip()


def ensure_unique_display_names(root: ET.Element) -> int:
    """Avoid duplicate XMLTV display-name values while preserving tvg-id coverage."""
    seen: dict[str, int] = {}
    renamed = 0
    for channel in root.findall("channel"):
        name = _first_display_name(channel)
        if not name:
            continue
        seen[name] = seen.get(name, 0) + 1
        if seen[name] == 1:
            continue
        display = channel.find("display-name")
        if display is None:
            display = ET.SubElement(channel, "display-name", {"lang": "id"})
        tvg_id = channel.get("id", "").strip()
        suffix = tvg_id or str(seen[name])
        display.text = f"{name} ({suffix})"
        renamed += 1
    return renamed


def audit_epg(root: ET.Element, playlist_channels: OrderedDict[str, PlaylistChannel]) -> dict[str, int]:
    channel_ids = [ch.get("id", "").strip() for ch in root.findall("channel")]
    programme_ids = [pr.get("channel", "").strip() for pr in root.findall("programme")]
    channel_id_set = {cid for cid in channel_ids if cid}
    programme_id_set = {cid for cid in programme_ids if cid}
    playlist_id_set = set(playlist_channels.keys())

    display_names = [_first_display_name(ch) for ch in root.findall("channel")]
    channel_title_keys: dict[str, set[str]] = {}
    for channel in root.findall("channel"):
        cid = channel.get("id", "").strip()
        if cid:
            channel_title_keys[cid] = _channel_title_keys(
                cid,
                [dn.text or "" for dn in channel.findall("display-name")],
            )

    placeholder_programmes = 0
    bad_programme_titles = 0
    for programme in root.findall("programme"):
        cid = programme.get("channel", "").strip()
        title = (programme.findtext("title") or "").strip()
        if title == "Jadwal belum tersedia":
            placeholder_programmes += 1
            continue
        if _is_generic_bad_programme_title(title):
            bad_programme_titles += 1
            continue
        if cid and _is_bad_programme_title(title, cid, channel_title_keys):
            bad_programme_titles += 1

    return {
        "audit_missing_channels": len(playlist_id_set - channel_id_set),
        "audit_missing_programmes": len(playlist_id_set - programme_id_set),
        "audit_duplicate_channel_ids": len(channel_ids) - len(channel_id_set),
        "audit_duplicate_display_names": len(display_names) - len(set(display_names)),
        "audit_placeholder_programmes": placeholder_programmes,
        "audit_bad_programme_titles": bad_programme_titles,
    }


def generate(m3u_path: Path, output_path: Path, source_paths: list[Path]) -> dict[str, int]:
    playlist_channels = parse_playlist(m3u_path)
    source_channels, source_programmes, parsed_sources, filtered_bad_titles = read_sources(source_paths)

    root = ET.Element(
        "tv",
        {
            "generator-info-name": "dhanytv-custom-epg",
            "generator-info-url": "https://github.com/dhasap/dhanytv",
        },
    )

    real_channel_count = 0
    fallback_channel_count = 0
    manual_mapped_count = 0
    name_matched_count = 0
    real_programme_count = 0
    placeholder_programme_count = 0
    final_bad_programme_titles_filtered = 0

    name_index = build_name_index(source_channels, source_programmes)
    resolved: dict[str, ET.Element] = {}
    exact_ok: dict[str, bool] = {}
    fallback_ids: dict[str, str | None] = {}

    for tvg_id, info in playlist_channels.items():
        manual_hit = tvg_id in MANUAL_ID_MAP and MANUAL_ID_MAP[tvg_id] in source_channels
        exact_ok[tvg_id] = _exact_id_ok(tvg_id, info, source_channels)
        fallback_id = None
        if not manual_hit and not exact_ok[tvg_id]:
            fallback_id = find_fallback_source(tvg_id, info, source_channels, name_index)
        fallback_ids[tvg_id] = fallback_id

        ch = _resolve_channel(tvg_id, info, source_channels, fallback_id)
        resolved[tvg_id] = ch
        root.append(ch)

        if manual_hit:
            manual_mapped_count += 1
            real_channel_count += 1
        elif exact_ok[tvg_id]:
            real_channel_count += 1
        elif fallback_id:
            name_matched_count += 1
            real_channel_count += 1
        else:
            fallback_channel_count += 1

    for tvg_id in playlist_channels.keys():
        info = playlist_channels[tvg_id]
        programmes = _resolve_programmes(tvg_id, source_programmes,
                                         exact_ok=exact_ok[tvg_id],
                                         fallback_id=fallback_ids[tvg_id])
        if programmes:
            # Kunci yang sama dengan audit_epg(): semua display-name kanal
            # hasil resolve (bisa dari sumber lain) + nama playlist.
            names = [info.name] + [dn.text or "" for dn in resolved[tvg_id].findall("display-name")]
            final_title_keys = {tvg_id: _channel_title_keys(tvg_id, names)}
            filtered_programmes: list[ET.Element] = []
            for programme in programmes:
                title = programme.findtext("title") or ""
                if _is_generic_bad_programme_title(title) or _is_bad_programme_title(title, tvg_id, final_title_keys):
                    final_bad_programme_titles_filtered += 1
                    continue
                filtered_programmes.append(programme)
            programmes = filtered_programmes
        programmes = normalise_programme_window(programmes)
        if programmes:
            for programme in programmes:
                root.append(programme)
                real_programme_count += 1
        else:
            placeholders = make_placeholder_programmes(tvg_id)
            for programme in placeholders:
                root.append(programme)
            placeholder_programme_count += len(placeholders)

    duplicate_display_names_renamed = ensure_unique_display_names(root)
    audit_stats = audit_epg(root, playlist_channels)
    # Hanya masalah struktural yang menggagalkan run; judul buruk cuma peringatan.
    if (
        audit_stats["audit_missing_channels"]
        or audit_stats["audit_missing_programmes"]
        or audit_stats["audit_duplicate_channel_ids"]
        or audit_stats["audit_duplicate_display_names"]
    ):
        raise RuntimeError(f"EPG audit failed: {audit_stats}")
    if audit_stats["audit_bad_programme_titles"]:
        print(f"WARNING: {audit_stats['audit_bad_programme_titles']} programme masih "
              "berjudul nama kanal / generik (tidak menggagalkan run)")

    tree = ET.ElementTree(root)
    ET.indent(tree, space="  ")
    tree.write(output_path, encoding="unicode", xml_declaration=True)

    return {
        "playlist_tvg_ids": len(playlist_channels),
        "sources_parsed": parsed_sources,
        "bad_programme_titles_filtered": filtered_bad_titles + final_bad_programme_titles_filtered,
        "bad_programme_titles_filtered_source": filtered_bad_titles,
        "bad_programme_titles_filtered_after_merge": final_bad_programme_titles_filtered,
        "source_channels_matched": real_channel_count,
        "manual_mapped": manual_mapped_count,
        "name_or_feed_matched": name_matched_count,
        "fallback_channels_created": fallback_channel_count,
        "real_programmes": real_programme_count,
        "placeholder_programmes": placeholder_programme_count,
        "duplicate_display_names_renamed": duplicate_display_names_renamed,
        **audit_stats,
        "output_kb": round(output_path.stat().st_size / 1024),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate dhanytv XMLTV EPG with fallback coverage")
    parser.add_argument("--m3u", default="dhanytv.m3u", help="Input M3U playlist")
    parser.add_argument("--output", default="epg.xml", help="Output XMLTV file")
    parser.add_argument(
        "--sources",
        nargs="*",
        default=[
            # epgshare01.online (highest quality, most programmes)
            "epgshare01_ID1.xml", "epgshare01_SG1.xml", "epgshare01_MY1.xml",
            "epgshare01_CA2.xml", "epgshare01_IT1.xml", "epgshare01_FR1.xml",
            "epgshare01_AE1.xml", "epgshare01_IN1.xml", "epgshare01_ALJAZEERA1.xml",
            # open-epg.com
            "open_epg_indonesia.xml",
            # AqFad2811/epg
            "indonesia.xml", "astro.xml", "singapore.xml", "rtmklik.xml",
            "unifitv.xml", "aqfad_epg.xml", "sooka.xml",
        ],
        help="XMLTV source files (.xml or .xml.gz)",
    )
    args = parser.parse_args()

    stats = generate(Path(args.m3u), Path(args.output), [Path(src) for src in args.sources])
    print("=== EPG generation summary ===")
    for key, value in stats.items():
        print(f"{key}: {value}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
