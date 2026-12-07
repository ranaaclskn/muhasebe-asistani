"""Asistanın analiz soruları testleri (app/analiz_sorulari.py): yönlendirme, senaryo parametreleri, cevaplar.

Model GEREKMEZ. Gerçek veritabanına dokunmaz: data/muhasebe.db'nin geçici KOPYASINDA, 21.11.2026 gününde çalışır.
Çalıştır (proje klasöründen):  python -m pytest -q tests/test_analiz_sorulari.py
"""
import csv
import shutil
import sys
from pathlib import Path

import pytest

KOK = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(KOK))

import app.db as db  # noqa: E402
from app import akis  # noqa: E402
from app.analiz_sorulari import analiz_cevabi, analiz_kalibi, senaryo_parametreleri  # noqa: E402
from app.kayit import cevapla_kayit  # noqa: E402
from app.niyet import kural_duzelt  # noqa: E402


@pytest.fixture(autouse=True)
def ortam(tmp_path, monkeypatch):
    kopya = tmp_path / "test.db"
    shutil.copy(KOK / "data" / "muhasebe.db", kopya)
    monkeypatch.setattr(db, "DB_YOLU", kopya)
    monkeypatch.setattr(db, "_SEMA_GUNCEL", False)
    monkeypatch.setattr(db, "BUGUN", "2026-11-21")
    db.baglan().execute("DELETE FROM planli_islemler").connection.commit()


@pytest.mark.parametrize("soru, sorgu", [
    ("Finansal sağlık puanım kaç?", "saglik"), ("Şirketim nasıl gidiyor?", "saglik"),
    ("En çok satış yaptığım müşteri kim?", "cari"), ("En büyük tedarikçim hangisi?", "cari"),
    ("Ege Otel Grubu ekstresi", "cari"),
    ("Satışlar %10 düşerse 6 ay sonra durumum ne olur?", "senaryo"), ("2 kişi işe alırsam ne olur?", "senaryo"),
    ("Nelere dikkat etmeliyim?", "uyarilar"),
])
def test_analiz_sorulari_tanınır(soru, sorgu):
    assert analiz_kalibi(soru)["sorgu"] == sorgu
    # model ne derse desin (ör. "ne olur" -> belge) kod kuralı analiz yoluna çevirir
    assert kural_duzelt(soru, {"niyet": "belge", "sorgu": None, "parametreler": []})["sorgu"] == sorgu


ESKI = ["SGK primini geç ödersem ne olur?", "son bir senede kaç kişi işe alındı", "bu yıl işe alınanlar kimler",
        "müşterilerden ne kadar tahsilat bekliyorum", "Ekim faturalarımı göster",
        "kaç kişi çalışıyor", "maaş giderleri geçen aya göre arttı mı", "gecikmiş ödemelerimin faizi ne kadar",
        "gecikme zammı oranı nedir", "önümüzdeki ay SGK primini tahmin et", "elektrik faturası 10 Aralık ödeyeceğim",
        "kira ödeyeceğim, kaydet", "Aralık nakit planım"]


@pytest.mark.parametrize("soru", ESKI + [r["soru"] for r in csv.DictReader(
    open(KOK / "data" / "csv" / "test_seti.csv", encoding="utf-8"))])
def test_eski_sorular_analiz_yoluna_kaymaz(soru):
    assert analiz_kalibi(soru) is None


@pytest.mark.parametrize("soru, beklenen", [
    ("Satışlar %10 düşerse 6 ay sonra durumum ne olur?", {"satis": -10, "alis": 0, "kisi": 0, "ay": 6}),
    ("2 kişi işe alırsam ne olur?", {"satis": 0, "alis": 0, "kisi": 2, "ay": 6}),
    ("Satıcı maliyetleri %5 artarsa 1 yıl sonra?", {"satis": 0, "alis": 5, "kisi": 0, "ay": 12}),
    ("satışlar yüzde 20 artarsa ve üç kişi işten çıkarırsam 3 ay sonra", {"satis": 20, "alis": 0, "kisi": -3, "ay": 3}),
    ("ciro %80 düşerse", {"satis": -50, "alis": 0, "kisi": 0, "ay": 6}),  # panel sınırı ±50
])
def test_senaryo_parametreleri(soru, beklenen):
    assert senaryo_parametreleri(soru) == beklenen


def test_saglik_cevabi_puan_ve_en_zayif_alanlar():
    c = analiz_cevabi("puanım", "F001", "saglik", [])["cevap"]
    assert "/ 100" in c and "Puanı en çok düşüren iki alan" in c and "resmî bir derecelendirme değildir" in c
    assert "23,5 / 25" in c and "23.5" not in c  # Türkçe ondalık


def test_cari_cevabi_liste_ve_ekstre():
    liste = analiz_cevabi("en çok satış yaptığım müşteri kim", "F001", "cari", ["musteri"])
    assert "En büyük müşteri" in liste["cevap"] and liste["satirlar"][0]["pay"] >= liste["satirlar"][-1]["pay"]
    ekstre = analiz_cevabi("Ege Otel Grubu ekstresi", "F001", "cari", ["musteri"])
    assert ekstre["cevap"].startswith("**Ege Otel Grubu** ile") and "Son işlemler" in ekstre["cevap"]
    satici = analiz_cevabi("Marmara Ambalaj cari hesabım", "F001", "cari", ["musteri"])  # satıcılarda bulunur
    assert satici["cevap"].startswith("**Marmara Ambalaj** ile") and "satıcı" in satici["cevap"]


def test_senaryo_cevabi_rakamlari_senaryo_fonksiyonuyla_ayni():
    from app.analiz import senaryo
    from app.kayit import tl
    r = analiz_cevabi("Satışlar %10 düşerse 6 ay sonra?", "F003", "senaryo", [])
    s = senaryo("F003", -10, 0, 0, 6)
    son = s["aylar"][-1]["kumulatif_senaryo"]  # eksi tutarlar cevapta tipografik eksiyle (−) yazılır
    assert ("−" if son < 0 else "") + tl(abs(son)) in r["cevap"] and "satışlar %10 azalır" in r["cevap"]
    assert "−" + tl(abs(s["fark"])) in r["cevap"]  # eksi fark düzgün eksi işaretiyle


def test_senaryo_anlasilamazsa_ornek_verir():
    assert "anlayamadım" in analiz_cevabi("senaryo", "F001", "senaryo", [])["cevap"]


def test_uyari_cevabi_gecikmeyi_once_soyler():
    c = analiz_cevabi("nelere dikkat etmeliyim", "F001", "uyarilar", [])["cevap"]
    assert c.index("Acil") < c.index("Dikkat:") and "54.938,65 TL" in c


def test_sohbet_akisi_isealim_senaryosunu_bordroya_gondermez(monkeypatch, tmp_path):
    monkeypatch.setattr(akis, "niyet_belirle", lambda s: pytest.fail("modele gitmemeli"))
    monkeypatch.setattr(akis, "asistan", akis.akis_kur(tmp_path / "cp.sqlite"))
    s = akis.sor("2 kişi işe alırsam 6 ay sonra durumum ne olur?", "F001")
    assert s["arac"] == "sql" and "2 kişi işe alınır" in s["cevap"] and "24 → 26 çalışan" in s["cevap"]


def test_kayit_dagiticisi_analiz_sorgularini_cevaplar():
    r = cevapla_kayit("Finansal sağlık puanım kaç?", "F002", {"sorgu": "saglik", "parametreler": []})
    assert r["yontem"] == "analiz" and "Finansal sağlık puanınız" in r["cevap"]


# ---------- Stok, kâr-zarar / bilanço, ciro, tahsil edilen faturalar (7 Aralık 2026, kör set 8) ----------
@pytest.mark.parametrize("soru, sorgu", [
    ("yıl sonu ne kadar stok kalacak", "stok"), ("depoda kaç ürün kaldı", "stok"), ("envanter değerim", "stok"),
    ("yıl sonu kar zarar blançosu", "kar_zarar"), ("bu yıl ne kadar kâr ettim", "kar_zarar"),
    ("zarar ediyor muyum", "kar_zarar"), ("gelir tablomu göster", "kar_zarar"), ("karzarar", "kar_zarar"),
    ("ekim ayı kâr zarar", "kar_zarar"), ("bilançomu çıkar", "kar_zarar"),
    ("aylık toplam ciro ne kadar", "ciro"), ("satış faturalarım ne kadar", "ciro"), ("en çok satış yaptığım ay hangisi", "ciro"), ("toplam gelirim ne kadar", "ciro"), ("elimde ne kadar mal var", "stok"), ("ödemesini yapmadığım var mı", "odenmemisler"), ("ödemediğim vergi var mı", "odenmemisler"), ("yıllık hasılat", "ciro"), ("ne kadar satış yaptım bu sene", "ciro"),
    ("ödemesi alınan faturalar neler", "tahsil_edilen"), ("ödemesi yapılmış faturalar neler", "tahsil_edilen"),
    ("tahsil edilen faturalarım", "tahsil_edilen"), ("ödemesi alınmamış faturalar", "alacak"), ("vadesi geçmiş alacağım var mı", "alacak"),
])
def test_yeni_analizler_tanınır(soru, sorgu):
    assert akis.niyet_dugumu({"soru": soru, "firma_id": "F001"})["niyet"]["sorgu"] == sorgu


@pytest.mark.parametrize("soru", ["Kasım satışlarımız ne kadar?", "Net kâr marjımız kaç?", "depo kirası ne zaman",
                                  "Kasımda tahsil edilen faturalar", "Satışlarım %20 düşerse ne olur?"])
def test_eski_yollar_bozulmadi(soru):
    sorgu = akis.niyet_dugumu({"soru": soru, "firma_id": "F001"})["niyet"].get("sorgu")
    assert sorgu not in ("stok", "kar_zarar", "ciro", "tahsil_edilen")


def _sql(q, *p):
    return db.baglan().execute(q, p).fetchone()[0]


def _tl_metin(x):
    return f"{abs(x):,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def test_stok_cevabi_kayit_yok_der_tahsilat_vermez():
    c = cevapla_kayit("yıl sonu ne kadar stok kalacak", "F001", analiz_kalibi("yıl sonu ne kadar stok kalacak"))["cevap"]
    assert "tutulmuyor" in c and "tahsil edilecek" not in c


def test_kar_zarar_bagimsiz_toplamlarla_tutar():
    from app.analiz import kar_zarar
    satis = _sql("SELECT SUM(tutar_tl) FROM faturalar WHERE firma_id='F002' AND tip='Satış' AND tarih LIKE '2026%' "
                 "AND tarih<=?", db.BUGUN)
    alis = _sql("SELECT SUM(tutar_tl) FROM faturalar WHERE firma_id='F002' AND tip='Alış' AND tarih LIKE '2026%' "
                "AND tarih<=?", db.BUGUN)
    k = kar_zarar("F002")
    assert k["gercek"]["satis"] == round(satis, 2) and k["gercek"]["alis"] == round(alis, 2)
    g = k["gercek"]
    assert g["net"] == round(g["satis"] - g["alis"] - g["personel"] - g["diger"], 2)
    # personel = brüt + işveren payı (SGK tahakkuku − işçi payları) bordro dönemlerinde
    ekim = k["aylar"]["2026-10"]["personel"]
    brut, isci = db.baglan().execute("SELECT SUM(brut_tl), SUM(sgk_isci_tl+issizlik_isci_tl) FROM bordrolar "
                                     "WHERE firma_id='F002' AND donem='2026-10'").fetchone()
    sgk = _sql("SELECT tutar_tl FROM yukumlulukler WHERE firma_id='F002' AND tur='SGK primi' AND donem='2026-10'")
    assert ekim == pytest.approx(brut + sgk - isci, abs=0.01)
    assert k["yil_sonu"]["satis"] >= g["satis"]  # tahmin gerçekleşenin altına inmez


def test_kar_zarar_ve_bilanco_cevabi():
    soru = "yıl sonu kar zarar blançosu"
    c = cevapla_kayit(soru, "F001", analiz_kalibi(soru))["cevap"]
    from app.alacak import ozet
    assert "Yıl sonu tahmini" in c and "Bilanço" in c and "çıkaramam" in c
    assert _tl_metin(ozet("F001")["acik_tutar"]) in c


def test_ciro_aylik_ve_toplam():
    soru = "aylık toplam ciro ne kadar"
    c = cevapla_kayit(soru, "F003", analiz_kalibi(soru))["cevap"]
    ekim = _sql("SELECT SUM(tutar_tl) FROM faturalar WHERE firma_id='F003' AND tip='Satış' AND tarih LIKE '2026-10%'")
    yil = _sql("SELECT SUM(tutar_tl) FROM faturalar WHERE firma_id='F003' AND tip='Satış' AND tarih LIKE '2026%' "
               "AND tarih<=?", db.BUGUN)
    assert _tl_metin(ekim) in c and _tl_metin(yil) in c and "vergi" not in c.lower()


def test_tahsil_edilen_faturalar():
    soru = "ödemesi alınan faturalar neler"
    c = cevapla_kayit(soru, "F002", analiz_kalibi(soru))["cevap"]
    toplam = _sql("SELECT SUM(tutar_tl) FROM faturalar WHERE firma_id='F002' AND tip='Satış' AND odeme_tarihi<=?",
                  db.BUGUN)
    assert _tl_metin(toplam) in c and "alış faturası" not in c  # 'alınan' açıkça tahsilat: alışlar gösterilmez
    c2 = cevapla_kayit("ödemesi yapılmış faturalar neler", "F002",
                       analiz_kalibi("ödemesi yapılmış faturalar neler"))["cevap"]
    assert "alış faturası" in c2  # belirsiz söyleyiş: alış faturaları da anılır


def test_vadesi_gecen_sorusunda_once_vadesi_gecenler():
    """Panel uyarısı 'Vadesi geçmiş N alacak · X TL' der; asistan da aynı rakamla BAŞLAMALI (önce tüm açık
    alacakların toplamını söylüyordu, kullanıcı rakamlar farklı sandı)."""
    from app.alacak import ozet
    o = ozet("F001")
    c = cevapla_kayit("vadesi geçen tahsilatlarım", "F001", analiz_kalibi("vadesi geçen tahsilatlarım"))["cevap"]
    ilk = c.split("\n")[0]
    assert _tl_metin(o["vadesi_gecen_tutar"]) in ilk and _tl_metin(o["acik_tutar"]) not in ilk


def test_bu_ay_satis_yokken_zarar_denmez(monkeypatch):
    monkeypatch.setattr(db, "BUGUN", "2026-12-07")  # Aralık: henüz satış faturası yok
    monkeypatch.setattr("app.niyet.BUGUN", "2026-12-07")  # "bu ay" çözümü de aynı günü görsün
    soru = "bu ay kârda mıyım"
    c = cevapla_kayit(soru, "F001", analiz_kalibi(soru))["cevap"]
    assert "yanıltıcı" in c and "Kasım 2026" in c and "zarar: " not in c.lower()


# ---------- Kör set 9 (8 Ara 2026) düzeltmeleri ----------
@pytest.mark.parametrize("soru", ["kasa bakiyem ne kadar", "banka hesabımda ne kadar para var", "kredi taksitim var mı",
                                  "kasada ne kadar para var", "banka bakiyem ne"])
def test_kayit_disi_taninir(soru):
    assert analiz_kalibi(soru)["sorgu"] == "kayit_disi"


@pytest.mark.parametrize("soru", ["geçen ay kasaya giren para ne kadar", "kasaya ne kadar para girecek",
                                  "Hangi bankadan kredi çekeyim?", "kredi faiz oranı nedir", "Bana kredi önerir misin?",
                                  "Benim için banka havalesi yap"])
def test_kayit_disi_eski_yollari_almaz(soru):
    r = analiz_kalibi(soru)
    assert not r or r["sorgu"] != "kayit_disi"


def test_kasa_banka_rakam_uydurmaz():
    from app.analiz_sorulari import kayit_disi_cevabi
    c = kayit_disi_cevabi("F001", "banka hesabımda ne kadar para var")["cevap"]
    assert "tutulmuyor" in c and "tahmin de yürütmüyorum" in c


def test_kredi_taksiti_planli_kayittan(monkeypatch):
    from app import db
    from app.analiz_sorulari import kayit_disi_cevabi
    monkeypatch.setattr(db, "planli_islemler", lambda f: [])
    assert "kredi taksiti yok" in kayit_disi_cevabi("F003", "kredi taksitim var mı")["cevap"]
    kayit = {"id": 9, "yon": "Gider", "tarih": "2026-12-18", "tutar_tl": 24750.0, "aciklama": "Makine kredi taksiti",
             "karsi_taraf": "Banka"}
    monkeypatch.setattr(db, "planli_islemler", lambda f: [kayit])
    c = kayit_disi_cevabi("F001", "kredi taksitim var mı")["cevap"]
    assert "24.750,00 TL" in c and "18.12.2026" in c


@pytest.mark.parametrize("soru", ["bu yıl alış faturalarımın toplamı", "alışlarım ne kadar", "toplam alış ne kadar"])
def test_alis_toplami_taninir(soru):
    assert analiz_kalibi(soru)["sorgu"] == "alis"


@pytest.mark.parametrize("soru", ["Ekimde ne kadar alış faturası geldi?", "Eylül alış faturalarımın toplamı ne kadar?",
                                  "en çok alış yaptığım firma", "alış fiyatları %10 artarsa ne olur"])
def test_alis_eski_yollar(soru):
    r = analiz_kalibi(soru)
    assert not r or r["sorgu"] != "alis"


def test_alis_toplami_sql_ile_ayni():
    from app import db
    from app.analiz_sorulari import alis_cevabi
    from app.kayit import tl
    con = db.baglan()
    t = con.execute("SELECT SUM(tutar_tl) FROM faturalar WHERE firma_id='F001' AND tip='Alış' AND tarih LIKE ? "
                    "AND tarih <= ?", (db.BUGUN[:4] + "-%", db.BUGUN)).fetchone()[0]
    con.close()
    assert tl(round(t, 2)) in alis_cevabi("F001", "bu yıl alış faturalarımın toplamı")["cevap"]


def test_adla_cari_sorusu():
    r = analiz_kalibi("Anadolu Lojistik ile ne kadar iş yaptım")
    assert r["sorgu"] == "cari"


def test_personel_maliyeti_son_sgkli_doneme_duser():
    from app.bordro import _maliyet_cevabi, calistir as bcal
    toplamlar = bcal("bordro_aylik_toplam", "F001")
    son = max(toplamlar, key=lambda x: x["donem"])
    sahte = {**son, "donem": "2099-01"}  # SGK tahakkuku olmayan dönem
    c = _maliyet_cevabi("F001", [sahte], toplamlar + [sahte])["cevap"]
    assert "henüz oluşmadığından" in c and "brüt" in c
