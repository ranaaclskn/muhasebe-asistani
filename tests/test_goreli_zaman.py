"""Göreli zaman ifadeleri (kör set 7, 5 Aralık 2026; ilk ölçüm 9/27): önceki ay, iki ay önce, sonraki ay, iki ay sonra,
son/önceki/geçmiş N ay, önümüzdeki/sonraki/gelecek N ay. Model GEREKMEZ. Senaryo günü: 11.11.2026 (conftest).
Beklenen tutarlar asistandan bağımsız, ham SQL ile hesaplanır.
"""
import shutil
import sqlite3
import sys
from pathlib import Path

import pytest

KOK = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(KOK))

import app.akis as akis  # noqa: E402
import app.db as db  # noqa: E402
from app.kayit import gelecek_aylar_cevabi, tl  # noqa: E402
from app.niyet import goreli_odeme_niyeti, goreli_zaman, gun_araligi, _soru_ayi  # noqa: E402


@pytest.fixture(autouse=True)
def gecici_db(tmp_path, monkeypatch):
    kopya = tmp_path / "test.db"
    shutil.copy(KOK / "data" / "muhasebe.db", kopya)
    monkeypatch.setattr(db, "DB_YOLU", kopya)
    monkeypatch.setattr(db, "_SEMA_GUNCEL", False)
    db.baglan().execute("DELETE FROM planli_islemler").connection.commit()
    monkeypatch.setattr(akis, "asistan", akis.akis_kur(tmp_path / "checkpoint.sqlite"))
    monkeypatch.setattr(akis, "niyet_belirle", lambda s: pytest.fail(f"modele gitti: {s}"))


def sql(q, *p):
    con = sqlite3.connect(db.DB_YOLU)
    r = con.execute(q, p).fetchall()
    con.close()
    return r


@pytest.mark.parametrize("ifade, beklenen", [
    ("geçen ay", ("ay", "2026-10")), ("önceki ay", ("ay", "2026-10")), ("bir önceki ayın", ("ay", "2026-10")),
    ("iki ay önce", ("ay", "2026-09")), ("3 ay önce", ("ay", "2026-08")),
    ("sonraki ay", ("ay", "2026-12")), ("önümüzdeki ay", ("ay", "2026-12")), ("iki ay sonra", ("ay", "2027-01")),
    ("son 5 ayda", ("aralik", "2026-06", "2026-10")), ("önceki beş ay", ("aralik", "2026-06", "2026-10")),
    ("geçmiş 4 ayda", ("aralik", "2026-07", "2026-10")),
    ("önümüzdeki iki ay", ("aralik", "2026-12", "2027-01")), ("sonraki 2 ayda", ("aralik", "2026-12", "2027-01")),
    ("gelecek üç ayın", ("aralik", "2026-12", "2027-02")),
    ("aynı ay", None), ("ayrıca", None), ("bu ay", None),
])
def test_goreli_zaman(ifade, beklenen):
    assert goreli_zaman(ifade) == beklenen


@pytest.mark.parametrize("soru, sorgu, param", [
    ("önceki ay ne kadar vergi ödedim", "odenenler", ["2026-10"]),
    ("3 ay önce hangi ödemeleri yaptım", "odenenler", ["2026-08"]),
    ("üç ay önce ne kadar kdv ödedim", "odenenler", ["2026-08", "KDV"]),
    ("önceki ayın kdv'si ne kadar", "durum", ["KDV", "2026-10"]),
    ("önceki beş ayda ödediğim toplam vergi", "odeme_araligi", ["2026-06", "2026-10"]),
    ("iki ay sonra ne kadar ödemem olur", "ay_odemeleri", ["2027-01"]),
    ("önümüzdeki iki ay ne kadar vergi ödeyeceğim", "gelecek_aylar", ["2026-12", "2027-01"]),
])
def test_goreli_odeme_yonlendirme(soru, sorgu, param):
    n = goreli_odeme_niyeti(soru)
    assert (n["sorgu"], n["parametreler"]) == (sorgu, param)


@pytest.mark.parametrize("soru", ["Satışlar %10 düşerse 6 ay sonra durumum ne olur?", "geçen ay maaşlara ne kadar ödedik",
                                  "geçen ay kasaya giren para ne kadar", "önceki ayın faturalarını göster",
                                  "gelecek ay kdv son günü ne zaman"])
def test_baska_yollar_karismaz(soru):
    assert goreli_odeme_niyeti(soru) is None


def test_son_gunu_on_gun_sanilmaz():
    # "s-on gün-ü" içindeki "on gün" sayı sanılıp "önümüzdeki 10 gün" cevabı veriliyordu
    assert gun_araligi("gelecek ay kdv son günü ne zaman") is None
    assert _soru_ayi("önceki ayın faturalarını göster") == "2026-10"
    assert _soru_ayi("iki ay önceki maaş toplamı") == "2026-09"


def test_onceki_ay_odenenler_ucuca():
    s = akis.sor("önceki ay ne kadar vergi ödedim", "F001")
    toplam = round(sql("SELECT SUM(tutar_tl) FROM yukumlulukler WHERE firma_id='F001' AND odeme_tarihi LIKE '2026-10%'")[0][0], 2)
    assert s["arac"] == "sql" and tl(toplam) in s["cevap"]


def test_onumuzdeki_iki_ay_tahmin_ve_toplam():
    def ort(tur):
        r = sql("SELECT tutar_tl FROM yukumlulukler WHERE firma_id='F001' AND tur=? ORDER BY donem DESC LIMIT 3", tur)
        return round(sum(x[0] for x in r) / len(r), 2)
    ay = round(sum(ort(t) for t in ("KDV", "Muhtasar", "SGK primi")), 2)
    c = gelecek_aylar_cevabi("F001", "2026-12", "2027-01")["cevap"]
    assert "Aralık 2026" in c and "Ocak 2027" in c and tl(ay) in c and tl(round(2 * ay, 2)) in c


# --- Kullanıcı (5 Aralık): "kasım ayında sgk ödemesi ne kadardı" -> "kayıtlarınızda yok, muhasebecinize ileteyim" ---
def test_lokatif_ay_odeme_ayidir():
    # "ekim ayında / ekimde" = ödeme AYI (dönem değil); model Ekim DÖNEMİ sanıyordu
    n = goreli_odeme_niyeti("ekim ayında sgk ödemesi ne kadardı")
    assert (n["sorgu"], n["parametreler"]) == ("odenenler", ["2026-10", "SGK primi"])
    n = goreli_odeme_niyeti("aralık ayında sgk ne kadar ödeyeceğim")
    assert (n["sorgu"], n["parametreler"]) == ("ay_odemeleri", ["2026-12", "SGK primi"])
    s = akis.sor("ekim ayında sgk ödemesi ne kadardı", "F001")
    tutar = sql("SELECT tutar_tl FROM yukumlulukler WHERE firma_id='F001' AND tur='SGK primi' "
                "AND odeme_tarihi LIKE '2026-10%'")[0][0]
    assert tl(tutar) in s["cevap"]


def test_henuz_olusmamis_donem_son_gun_ve_tahmin():
    from app.kayit import cevapla_kayit
    r = cevapla_kayit("kasım sgk primi ne kadar", "F001",
                      {"niyet": "kayit", "sorgu": "durum", "parametreler": ["SGK primi", "2026-11"]})
    rows = sql("SELECT tutar_tl FROM yukumlulukler WHERE firma_id='F001' AND tur='SGK primi' ORDER BY donem DESC LIMIT 3")
    tahmin = round(sum(x[0] for x in rows) / len(rows), 2)
    assert "henüz kayıtlarınızda yok" in r["cevap"] and "31.12.2026" in r["cevap"] and tl(tahmin) in r["cevap"]
    assert "muhasebecinize" not in r["cevap"]


def test_eski_kayitsiz_donemde_tahmin_yurutulmez():
    from app.kayit import CEKIMSER, cevapla_kayit
    r = cevapla_kayit("2025 mart kdv'm ne kadardı", "F001",
                      {"niyet": "kayit", "sorgu": "durum", "parametreler": ["KDV", "2025-03"]})
    assert r["cevap"] == CEKIMSER
