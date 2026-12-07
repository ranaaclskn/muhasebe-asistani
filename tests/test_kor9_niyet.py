"""Kör set 9 (8 Ara 2026) niyet düzeltmeleri: model bu sorularda belgeye gidip UYDURUYOR ya da yanlış kayda gidiyordu."""
from datetime import date, timedelta

import pytest

from app import niyet
from app.db import calistir
from app.niyet import BUGUN, beri_araligi, goreli_odeme_niyeti, kural_duzelt, tek_gun

YARIN = (date.fromisoformat(BUGUN) + timedelta(days=1)).isoformat()
BOS = {"niyet": "belge", "sorgu": None, "parametreler": []}


def test_tek_gun():
    assert tek_gun("yarın ödemem var mı") == YARIN
    assert tek_gun("bugün ödenecek bir şey var mı") == BUGUN
    assert tek_gun("bugüne kadar ne ödedim") is None
    assert tek_gun("bugün itibarıyla borcum ne kadar") is None


@pytest.mark.parametrize("soru", ["yarın ödemem var mı", "yarın vergi ödemesi var mı", "yarın ne ödeyeceğim"])
def test_yarin_gun_odemelerine_gider(soru):
    r = kural_duzelt(soru, BOS)
    assert r["sorgu"] == "gun_odemeleri" and r["parametreler"] == [YARIN]


def test_beri_araligi():
    bu = BUGUN[:7]
    assert beri_araligi("temmuzdan beri ne kadar vergi ödedim") == (bu[:4] + "-07", bu)
    assert beri_araligi("mart ayından bu yana ödediğim kdv") == (bu[:4] + "-03", bu)
    assert beri_araligi("yılbaşından beri ne kadar ödedim") == (bu[:4] + "-01", bu)
    assert beri_araligi("temmuz kdv ne kadar") is None


def test_beri_odeme_araligina_gider():
    r = goreli_odeme_niyeti("temmuzdan beri ne kadar vergi ödedim")
    assert r["sorgu"] == "odeme_araligi" and r["parametreler"][:2] == [BUGUN[:4] + "-07", BUGUN[:7]]
    assert goreli_odeme_niyeti("temmuzdan beri kdv ödemelerim")["parametreler"][2:] == ["KDV"]
    assert goreli_odeme_niyeti("temmuzdan beri maaşlara ne kadar ödedim") is None  # bordro yolu


@pytest.mark.parametrize("soru", ["son ödediğim vergi hangisi", "en son hangi ödemeyi yaptım", "son yaptığım ödeme neydi"])
def test_son_odenen_odeme_gecmisine_gider(soru):
    r = kural_duzelt(soru, {"niyet": "kayit", "sorgu": "gecikmis", "parametreler": []})
    assert r["sorgu"] == "odeme_gecmisi"


@pytest.mark.parametrize("soru", ["son ödeme tarihi ne zaman", "kdv'yi en geç ne zaman ödemeliyim",
                                  "son ödeyeceğim vergi hangisi"])
def test_son_odenen_gelecegi_almaz(soru):
    assert not niyet._son_odenen_kalibi(niyet._kucuk(soru))


def test_odeme_gecmisi_tursuz_odeme_tarihine_gore():
    satirlar = calistir("odeme_gecmisi", "F001")
    tarihler = [s["odeme_tarihi"] for s in satirlar]
    assert satirlar and tarihler == sorted(tarihler, reverse=True)
    assert len({s["tur"] for s in calistir("odeme_gecmisi", "F001", "KDV")}) == 1


@pytest.mark.parametrize("soru", ["sıradaki son tarih", "bir sonraki son ödeme tarihi ne"])
def test_siradaki_son_tarih_en_yakin(soru):
    r = kural_duzelt(soru, {"niyet": "kayit", "sorgu": "gecikmis", "parametreler": []})
    assert r["sorgu"] in ("en_yakin", "siradaki_tur")


@pytest.mark.parametrize("soru", ["Hangi programlama dilini öğrenmeliyim?", "bu akşam hangi filmi izleyeyim"])
def test_konu_disi(soru):
    assert kural_duzelt(soru, BOS)["niyet"] == "kapsam_disi"


def test_konu_disi_alan_sorusunu_almaz():
    assert kural_duzelt("yazılım lisansı faturası ne kadar", BOS)["niyet"] != "kapsam_disi"
