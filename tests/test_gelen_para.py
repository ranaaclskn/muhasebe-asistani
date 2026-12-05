"""Altıncı kör setin (5 Aralık 2026) bulduğu hatalar için kalıcı testler (model GEREKMEZ):
- "kasım ayında gelen toplam ödeme", "ekimde müşterilerden ne kadar para geldi" -> o ayda TAHSİL EDİLEN para
  (önceden ödenecek vergilere / müşteri payına / planlı kayıtlara gidiyordu)
- "ekim kdv ödedik mi" -> şablon cevap, "henüz ödenmedi" açıkça yazılır (model bozuk cümle kuruyordu)
Beklenen tutarlar asistandan bağımsız, ham SQL ile hesaplanır. Senaryo günü: 11.11.2026 (conftest).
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
from app.config import BUGUN  # noqa: E402
from app.kayit import cevapla_kayit, tahsilat_cevabi, tl  # noqa: E402
from app.niyet import tahsilat_kalibi  # noqa: E402


@pytest.fixture(autouse=True)
def gecici_db(tmp_path, monkeypatch):
    kopya = tmp_path / "test.db"
    shutil.copy(KOK / "data" / "muhasebe.db", kopya)
    monkeypatch.setattr(db, "DB_YOLU", kopya)
    monkeypatch.setattr(db, "_SEMA_GUNCEL", False)
    db.baglan().execute("DELETE FROM planli_islemler").connection.commit()
    monkeypatch.setattr(akis, "asistan", akis.akis_kur(tmp_path / "checkpoint.sqlite"))
    # model çağrılırsa test başarısız olsun: bu soruların hepsi KODLA yönlendirilmeli
    monkeypatch.setattr(akis, "niyet_belirle", lambda s: pytest.fail(f"modele gitti: {s}"))


def gelen(firma, ay):
    con = sqlite3.connect(db.DB_YOLU)
    t = con.execute("SELECT COALESCE(SUM(tutar_tl),0) FROM faturalar WHERE firma_id=? AND tip='Satış' AND "
                    "odeme_tarihi LIKE ? AND odeme_tarihi<=?", (firma, ay + "%", BUGUN)).fetchone()[0]
    con.close()
    return round(t, 2)


@pytest.mark.parametrize("soru, ay", [
    ("kasım ayında gelen toplam ödeme ne kadar", "2026-11"),
    ("ekimde müşterilerden ne kadar para geldi", "2026-10"),
    ("eylül ayı tahsilat toplamı", "2026-09"),
    ("geçen ay kasaya giren para ne kadar", "2026-10"),
    ("ekim tahsilatları ne kadar", "2026-10"),
    ("eylülde tahsil ettiğim para", "2026-09"),
])
def test_ayda_gelen_para(soru, ay):
    assert tahsilat_kalibi(soru)[0] == ay
    s = akis.sor(soru, "F001")
    assert s["arac"] == "sql" and tl(gelen("F001", ay)) in s["cevap"]


@pytest.mark.parametrize("soru", [
    "bu ay vadesi gelen ödemeler", "kasımda gelen vergiler", "aralıkta ne kadar tahsilat gelecek",
    "müşterilerden ne kadar alacağım var", "ekim ayında giren çıkan para", "ekimde tahsil edilmemiş faturalar",
    "kasaya ne kadar para girecek", "Ekimde ne kadar alış faturası geldi?", "eylülde gelen faturalar",
])
def test_gelen_para_olmayan_sorular_karismaz(soru):
    assert tahsilat_kalibi(soru) is None


def test_bu_ay_gelen_ve_beklenen_ayri_soylenir():
    db.planli_islem_ekle("F001", 1, "Gelir", "2026-11-20", 30000, "Ek sipariş")
    c = tahsilat_cevabi("F001", "2026-11", "ödeme")["cevap"]
    assert tl(gelen("F001", "2026-11")) in c and "beklenen" in c and "30.000,00 TL" in c
    assert "vergi ödeyeceğim" in c  # "gelen ödeme" belirsiz: ödenecek vergiler için yol gösterir


def test_odendi_mi_sablonu_acik_soyler():
    # niyeti model bulur (burada elle veriyoruz); cümleyi artık model değil şablon kurar
    s = cevapla_kayit("ekim sgk ödedik mi", "F001",
                      {"niyet": "kayit", "sorgu": "durum", "parametreler": ["SGK primi", "2026-10"]})  # 11.11'de ödenmemiş
    assert "henüz ödenmedi" in s["cevap"] and "54.364,86 TL" in s["cevap"] and s["yontem"] == "liste"
    r = cevapla_kayit("eylül sgk primi ödendi mi", "F001",
                      {"niyet": "kayit", "sorgu": "durum", "parametreler": ["SGK primi", "2026-09"]})
    assert "tarihinde ödendi" in r["cevap"] and r["yontem"] == "liste"


@pytest.mark.parametrize("soru, sorgu, ay", [("Kasım ayı ödemelerim", "ay_odemeleri", "2026-11"),
                                             ("aralık ödemeleri", "ay_odemeleri", "2026-12"),
                                             ("ekim ayı ödemelerim", "odenenler", "2026-10")])
def test_kisa_ay_odemesi_sorusu_belgeye_gitmez(soru, sorgu, ay):
    # kör set 2 (Z006): model "Kasım ayı ödemelerim"i belge sanıp vergi takvimini anlatıyordu
    from app.niyet import kural_duzelt
    n = kural_duzelt(soru, {"niyet": "belge", "sorgu": None, "parametreler": []})
    assert (n["niyet"], n["sorgu"], n["parametreler"][0]) == ("kayit", sorgu, ay)


def test_tarihi_gecmis_planli_kayit_adiyla_bulunur():
    # sunum seti 5 Aralık: "Ofis kirası ne zaman?" kiranın tarihi geçince alakasız başka bir planlı ödemeyle
    # cevaplanıyordu (tarihi geçmiş kayıtlar eleniyordu). Gelecekte eşleşme yoksa geçmiş kayıt verilir.
    from app.kayit import planli_eslesen_cevabi, planli_eslesme
    kira = db.planli_islem_ekle("F001", 1, "Gider", "2026-11-05", 25000, "Ofis kirası (Kasım)", "Ev sahibi")
    db.planli_islem_ekle("F001", 1, "Gider", "2026-12-20", 36500, "Sunucu ve bulut hizmeti", "Bulut Veri Merkezi")
    assert planli_eslesme("Ofis kirası ne zaman?", "F001") == [str(kira)]
    c = planli_eslesen_cevabi("F001", str(kira))["cevap"]
    assert "05.11.2026" in c and "tarihi geçti" in c and "Sunucu" not in c
    gelecek = db.planli_islem_ekle("F001", 1, "Gider", "2026-12-05", 25000, "Ofis kirası (Aralık)", "Ev sahibi")
    assert planli_eslesme("Ofis kirası ne zaman?", "F001") == [str(gelecek)]  # gelecekteki varsa o önce


def test_ayin_beklenen_tahsilati_faturalari_da_sayar():
    # kullanıcı (5 Aralık): "ocak ayında gelecek olan tahsilat nedir" -> ay gözetilmeden TÜM açık faturalar veriliyordu
    from app.alacak import acik_alacaklar
    from app.kayit import cevapla_kayit
    db.planli_islem_ekle("F001", 1, "Gelir", "2026-12-20", 30000, "Ek sipariş", "Kent Market")
    acik = acik_alacaklar("F001")
    ay = "2026-12"
    beklenen = [a for a in acik if a["vade"][:7] == ay and a["gecikme_gun"] <= 0]
    r = cevapla_kayit("aralıkta ne kadar tahsilat bekliyorum", "F001",
                      {"niyet": "kayit", "sorgu": "beklenen_tahsilatlar", "parametreler": [ay]})
    toplam = round(sum(a["tutar"] for a in beklenen) + 30000, 2)
    assert tl(toplam) in r["cevap"] and "30.000,00 TL" in r["cevap"]
    for a in beklenen:
        assert a["id"] in r["cevap"]
    for a in acik:  # başka ayın vadesi listede yok
        if a["vade"][:7] != ay and a["gecikme_gun"] <= 0:
            assert a["id"] not in r["cevap"]
